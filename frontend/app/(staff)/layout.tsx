import { StaffProvider } from "@/components/StaffProvider";

export default function StaffLayout({ children }: { children: React.ReactNode }) {
  return <StaffProvider>{children}</StaffProvider>;
}
