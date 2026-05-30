// SPDX-License-Identifier: Apache-2.0
import { Alert } from "@mantine/core";

import { useSimContext } from "../context/SimContext";

export function ConnectionStatus() {
  const { apiHealthy, connected } = useSimContext();

  if (apiHealthy && connected) return null;

  if (!apiHealthy) {
    return (
      <Alert color="red" variant="filled" mb="sm">
        API unreachable — check that the WardSim backend is running.
      </Alert>
    );
  }

  return (
    <Alert color="yellow" variant="light" mb="sm">
      Event stream disconnected — reconnecting...
    </Alert>
  );
}
