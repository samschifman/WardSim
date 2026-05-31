// SPDX-License-Identifier: Apache-2.0
import {
  AppShell as MantineAppShell,
  Group,
  NavLink,
  Title,
} from "@mantine/core";
import { NavLink as RouterNavLink, Outlet, useLocation } from "react-router-dom";

import { ConnectionStatus } from "../components/ConnectionStatus";
import { SimStatusBar } from "../components/SimStatusBar";

export function AppShell() {
  const location = useLocation();

  return (
    <MantineAppShell
      header={{ height: 50 }}
      navbar={{ width: 180, breakpoint: "sm" }}
      padding="md"
    >
      <MantineAppShell.Header>
        <Group h="100%" px="md" justify="space-between">
          <Title order={3}>WardSim</Title>
          <SimStatusBar />
        </Group>
      </MantineAppShell.Header>

      <MantineAppShell.Navbar p="xs">
        <NavLink
          component={RouterNavLink}
          to="/"
          label="Dashboard"
          active={location.pathname === "/"}
        />
        <NavLink
          component={RouterNavLink}
          to="/scheduling"
          label="Scheduling"
          active={location.pathname.startsWith("/scheduling")}
        />
        <NavLink
          component={RouterNavLink}
          to="/staff"
          label="Staff"
          active={location.pathname.startsWith("/staff")}
        />
        <NavLink
          component={RouterNavLink}
          to="/ehr"
          label="EHR"
          active={location.pathname.startsWith("/ehr")}
        />
      </MantineAppShell.Navbar>

      <MantineAppShell.Main>
        <ConnectionStatus />
        <Outlet />
      </MantineAppShell.Main>
    </MantineAppShell>
  );
}
