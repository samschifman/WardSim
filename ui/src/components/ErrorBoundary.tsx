// SPDX-License-Identifier: Apache-2.0
import { Button, Code, Collapse, Stack, Text, Title } from "@mantine/core";
import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  error: Error | null;
  showDetails: boolean;
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null, showDetails: false };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("ErrorBoundary caught:", error, info);
  }

  render() {
    if (!this.state.error) return this.props.children;

    return (
      <Stack align="center" justify="center" mih="60vh" gap="md" p="xl">
        <Title order={2}>Something went wrong</Title>
        <Text c="dimmed">
          An unexpected error occurred. Try reloading the page.
        </Text>
        <Button onClick={() => window.location.reload()}>Reload</Button>
        <Button
          variant="subtle"
          size="xs"
          onClick={() =>
            this.setState((s) => ({ showDetails: !s.showDetails }))
          }
        >
          {this.state.showDetails ? "Hide details" : "Show details"}
        </Button>
        <Collapse in={this.state.showDetails}>
          <Code block>{this.state.error.message}</Code>
        </Collapse>
      </Stack>
    );
  }
}
