import type { Metadata } from "next";
import AuthForm from "../auth-form";

export const metadata: Metadata = {
  title: "Log in | School Note",
  description: "Sign in to access your School Note courses and lessons.",
};

export default function LoginPage() {
  return <AuthForm mode="login" />;
}
