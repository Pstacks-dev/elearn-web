import type { Metadata } from "next";
import AdminLoginForm from "../login-form";

export const metadata: Metadata = {
  title: "Administrator sign in | School Note",
  description: "Secure sign-in for School Note administrators.",
};

export default function AdminLoginPage() {
  return <AdminLoginForm />;
}
