import { Component } from 'react';
import { Link } from 'react-router-dom';

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, errorMessage: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      errorMessage: error?.message || 'An unexpected rendering error occurred.',
    };
  }

  componentDidCatch(error, info) {
    console.error('BEYOND UI ErrorBoundary caught error:', error, info);
  }

  handleReset = () => {
    this.setState({ hasError: false, errorMessage: '' });
  };

  handleClearSession = () => {
    try {
      sessionStorage.removeItem('beyond_session_analysis_v1');
      sessionStorage.removeItem('beyond_session_profile_v1');
    } catch {
      // Ignore storage errors
    }
    this.setState({ hasError: false, errorMessage: '' });
    window.location.href = '/dashboard';
  };

  render() {
    if (this.state.hasError) {
      return (
        <section className="shell section">
          <div className="state-box error-box" role="alert">
            <span className="kicker">SOMETHING WENT WRONG</span>
            <h2>Unable to display this view</h2>
            <p className="muted">
              {this.state.errorMessage ||
                'A temporary data or display issue interrupted this page.'}
            </p>
            <div className="hero-cta-row">
              <button type="button" className="btn btn-sm" onClick={this.handleReset}>
                Try again
              </button>
              <button
                type="button"
                className="btn btn-outline-dark btn-sm"
                onClick={this.handleClearSession}
              >
                Reset session data
              </button>
              <Link className="btn btn-outline-dark btn-sm" to="/" onClick={this.handleReset}>
                Back to Home
              </Link>
            </div>
          </div>
        </section>
      );
    }

    return this.props.children;
  }
}
