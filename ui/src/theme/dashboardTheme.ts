// SPDX-License-Identifier: Apache-2.0
import { createTheme, rem, type MantineColorsTuple } from "@mantine/core";

const slate: MantineColorsTuple = [
  "#F0F1F5",
  "#D8DAE3",
  "#B8BCC9",
  "#989DAF",
  "#787F95",
  "#5C647D",
  "#4B5269",
  "#3A4055",
  "#2A2F41",
  "#1A1F2E",
];

export const dashboardTheme = createTheme({
  primaryColor: "slate",
  colors: {
    slate,
  },
  fontFamily:
    'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
  fontFamilyMonospace: '"JetBrains Mono", "Fira Code", monospace',
  headings: {
    fontFamily:
      'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
    fontWeight: "600",
    sizes: {
      h1: { fontSize: rem(24), lineHeight: "1.3" },
      h2: { fontSize: rem(20), lineHeight: "1.35" },
      h3: { fontSize: rem(16), lineHeight: "1.4" },
      h4: { fontSize: rem(14), lineHeight: "1.45" },
    },
  },
  fontSizes: {
    xs: rem(12),
    sm: rem(13),
    md: rem(14),
    lg: rem(16),
    xl: rem(20),
  },
  spacing: {
    xs: rem(6),
    sm: rem(10),
    md: rem(16),
    lg: rem(20),
    xl: rem(28),
  },
  radius: {
    xs: rem(3),
    sm: rem(4),
    md: rem(6),
    lg: rem(10),
    xl: rem(14),
  },
  defaultRadius: "md",
  components: {
    Card: {
      defaultProps: {
        padding: "lg",
        radius: "md",
        withBorder: true,
      },
    },
    Button: {
      defaultProps: {
        size: "sm",
        radius: "md",
      },
    },
    Paper: {
      defaultProps: {
        radius: "md",
        withBorder: true,
        p: "md",
      },
    },
    Badge: {
      defaultProps: {
        variant: "light",
        size: "md",
        radius: "md",
      },
    },
  },
});
