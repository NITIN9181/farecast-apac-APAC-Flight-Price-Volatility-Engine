import { Component, type ErrorInfo, type ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
}

export default class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("ErrorBoundary caught:", error, info);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div
          className="error-boundary"
          role="alert"
          style={{
            background: "var(--board)",
            borderRadius: "var(--border-radius-base)",
            padding: 24,
            textAlign: "center",
            fontFamily: "var(--font-body)",
          }}
        >
          <p style={{ color: "var(--beacon-coral)", fontWeight: 500 }}>
            Something went wrong loading this section.
          </p>
          <button
            onClick={() => this.setState({ hasError: false })}
            style={{
              background: "var(--flap-amber)",
              color: "var(--tarmac)",
              border: "none",
              borderRadius: "var(--border-radius-base)",
              padding: "8px 20px",
              fontFamily: "var(--font-display)",
              fontWeight: 700,
              textTransform: "uppercase",
              cursor: "pointer",
              marginTop: 8,
            }}
          >
            Retry
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
