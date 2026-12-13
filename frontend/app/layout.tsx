import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = {title:"DeadStock Detective",description:"Inventory intelligence and financial recovery"};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en"><body>{children}</body></html>}