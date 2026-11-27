import type { Metadata } from "next";
import { NavigatorsPage } from "@/components/navigators/NavigatorsPage";
import "./navigators.css";

export const metadata: Metadata = {
  title: "BillBack for caseworkers and clinics",
  description:
    "One printable page for hospital financial counselors, legal-aid and library clinics, school social workers and community health workers.",
};

/** A page for the people who help many patients. Static; nothing about any patient is on it or stored. */
export default function Page() {
  return <NavigatorsPage />;
}
