import { Link } from 'react-router-dom';

export default function Hero() {
  return (
    <>
      <section className="hero shell" id="home">
        <div className="hero-copy">
          <span className="eyebrow">● &nbsp; BUILT FOR THE CURIOUS.</span>
          <h1>
            Don't just
            <br />
            graduate.
            <br />
            <em>Go beyound.</em>
          </h1>
          <p>
            Discover opportunities that take you beyond your degree and closer to your ambitions.
          </p>
          <div className="hero-cta-row">
            <Link className="btn" to="/discover">
              Find your next move ↗
            </Link>
            <Link className="btn btn-outline" to="/onboarding">
              Student onboarding
            </Link>
          </div>
          <small>Made for the next generation of professionals.</small>
        </div>

        <div className="hero-art">
          <div className="art-top">
            <span>THE NEXT CHAPTER</span>
            <span>01 / 06</span>
          </div>
          <div className="orbit">
            <div className="orbit-ring" />
            <div className="orbit-disc" />
            <Link to="/internships" className="bubble b1">
              Internships ↗
            </Link>
            <Link to="/hackathons" className="bubble b2">
              Hackathons
            </Link>
            <Link to="/scholarships" className="bubble b3">
              Scholarships
            </Link>
          </div>
          <div>
            <h2>There's more to you.</h2>
            <p>One platform. More possibilities.</p>
          </div>
        </div>
      </section>
      <div className="ticker">
        <div>
          DISCOVER <span>✳</span> BUILD <span>✳</span> CONNECT <span>✳</span> GROW
        </div>
      </div>
    </>
  );
}
