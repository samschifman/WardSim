// SPDX-License-Identifier: Apache-2.0
import { Anchor, Text } from "@mantine/core";
import { Link } from "react-router-dom";

const ROUTABLE_TYPES: Record<string, string> = {
  Patient: "/ehr/patient",
  Appointment: "/ehr/appointment",
  Practitioner: "/ehr/practitioner",
  Location: "/ehr/location",
  Organization: "/ehr/organization",
};

interface Props {
  reference?: string;
  display?: string;
}

export function ResourceLink({ reference, display }: Props) {
  if (!reference) return <Text span>—</Text>;

  const parts = reference.split("/");
  const resourceType = parts.length >= 2 ? parts[parts.length - 2] : "";
  const id = parts[parts.length - 1];
  const label = display || id;
  const basePath = ROUTABLE_TYPES[resourceType];

  if (!basePath) {
    return <Text span>{label}</Text>;
  }

  return (
    <Anchor component={Link} to={`${basePath}/${id}`} size="sm">
      {label}
    </Anchor>
  );
}
