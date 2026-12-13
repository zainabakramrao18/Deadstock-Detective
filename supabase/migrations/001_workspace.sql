create table public.workspace_actions (
    user_id uuid not null references auth.users(id) on delete cascade,
    dataset_key text not null check (length(dataset_key) <= 100),
    id uuid not null,
    revision int not null default 1,
    data jsonb not null,
    history jsonb not null default '[]'::jsonb,
    primary key (user_id, dataset_key, id)
);

create table public.workspace_preferences (
    user_id uuid primary key references auth.users(id) on delete cascade,
    data jsonb not null check (jsonb_typeof(data) = 'object')
);

alter table public.workspace_actions enable row level security;
alter table public.workspace_preferences enable row level security;

create policy own_actions on public.workspace_actions for select to authenticated using (auth.uid() = user_id);
create policy own_preferences on public.workspace_preferences for all to authenticated
    using (auth.uid() = user_id) with check (auth.uid() = user_id);

revoke all on public.workspace_actions, public.workspace_preferences from anon, authenticated;
grant select on public.workspace_actions to authenticated;
grant select, insert, update on public.workspace_preferences to authenticated;

create function public.write_workspace_action(
    dataset text, action_id uuid, expected_revision int, attributes jsonb
) returns public.workspace_actions
language plpgsql security definer set search_path = ''
as $rpc$
declare
    owner_id uuid := auth.uid();
    existing public.workspace_actions;
    current_status text;
    new_status text := attributes->>'status';
    event jsonb;
begin
    if owner_id is null then raise exception 'Sign in to save actions'; end if;
    if dataset is null or length(dataset) = 0 or length(dataset) > 100
       or jsonb_typeof(attributes) is distinct from 'object' or octet_length(attributes::text) > 12000
       or coalesce(length(trim(attributes->>'title')), 0) = 0 then
        raise exception 'Invalid action';
    end if;
    select * into existing from public.workspace_actions
    where user_id = owner_id and dataset_key = dataset and id = action_id for update;

    if found then
        if existing.revision is distinct from expected_revision then
            raise exception 'This action changed. Reload the tracker and try again.';
        end if;
        current_status := existing.data->>'status';
    elsif expected_revision is distinct from 0 then
        raise exception 'Action could not be found';
    end if;

    if coalesce(case current_status
       when 'Pending' then new_status in ('Pending', 'Approved', 'Rejected')
       when 'Approved' then new_status in ('Approved', 'In Progress', 'Rejected')
       when 'In Progress' then new_status in ('In Progress', 'Completed', 'Rejected')
       when 'Completed' then new_status = 'Completed'
       when 'Rejected' then new_status = 'Rejected'
       else new_status = 'Pending'
       end, false) = false then
        raise exception 'Invalid approval or completion transition';
    end if;

    event := jsonb_build_object('at', now(), 'from', current_status, 'status', new_status, 'note', attributes->>'note');
    if existing.id is null then
        insert into public.workspace_actions (user_id, dataset_key, id, data, history)
        values (owner_id, dataset, action_id, attributes, jsonb_build_array(event))
        returning * into existing;
    else
        update public.workspace_actions
        set data = attributes, revision = existing.revision + 1, history = existing.history || jsonb_build_array(event)
        where user_id = owner_id and dataset_key = dataset and id = action_id
        returning * into existing;
    end if;
    return existing;
end
$rpc$;

revoke all on function public.write_workspace_action(text, uuid, int, jsonb) from public, anon;
grant execute on function public.write_workspace_action(text, uuid, int, jsonb) to authenticated;
