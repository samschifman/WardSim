// SPDX-License-Identifier: Apache-2.0
import { createTheme, rem, type MantineColorsTuple } from "@mantine/core";

const clinicalBlue: MantineColorsTuple = [
  "#E8EEF7",
  "#C5D4EB",
  "#9BB5DB",
  "#7196CB",
  "#4A78BB",
  "#2B579A",
  "#244A84",
  "#1B3A6B",
  "#132A52",
  "#0C1C3A",
];

export const STATUS_COLORS = {
  critical: "#D32F2F",
  warning: "#ED6C02",
  normal: "#2E7D32",
  info: "#2B579A",
  inactive: "#868E96",
} as const;

export const ehrTheme = createTheme({
  primaryColor: "clinicalBlue",
  colors: {
    clinicalBlue,
  },
  fontFamily:
    'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  fontFamilyMonospace: '"JetBrains Mono", "Fira Code", monospace',
  headings: {
    fontFamily:
      'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    fontWeight: "600",
    sizes: {
      h1: { fontSize: rem(22), lineHeight: "1.3" },
      h2: { fontSize: rem(18), lineHeight: "1.35" },
      h3: { fontSize: rem(15), lineHeight: "1.4" },
      h4: { fontSize: rem(13), lineHeight: "1.45" },
    },
  },
  fontSizes: {
    xs: rem(11),
    sm: rem(12),
    md: rem(13),
    lg: rem(15),
    xl: rem(18),
  },
  spacing: {
    xs: rem(4),
    sm: rem(8),
    md: rem(12),
    lg: rem(16),
    xl: rem(24),
  },
  radius: {
    xs: rem(2),
    sm: rem(3),
    md: rem(4),
    lg: rem(8),
    xl: rem(12),
  },
  defaultRadius: "sm",
  components: {
    Table: {
      defaultProps: {
        striped: true,
        highlightOnHover: true,
        withTableBorder: true,
        withColumnBorders: false,
        fz: "sm",
        verticalSpacing: rem(6),
        horizontalSpacing: rem(10),
      },
    },
    Tabs: {
      styles: {
        tab: { fontWeight: 500, fontSize: rem(13) },
      },
    },
    Badge: {
      defaultProps: {
        variant: "light",
        size: "sm",
        radius: "sm",
      },
    },
    Card: {
      defaultProps: {
        padding: "md",
        radius: "sm",
        withBorder: true,
        shadow: "none" as const,
      },
    },
    Button: {
      defaultProps: {
        size: "sm",
        radius: "sm",
      },
    },
    Paper: {
      defaultProps: {
        radius: "sm",
        withBorder: true,
        shadow: "none" as const,
      },
    },
  },
});
