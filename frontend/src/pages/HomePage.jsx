import { Link } from 'react-router-dom';
import Hero from '../components/Hero.jsx';
import Categories from '../components/Categories.jsx';
import ResumeUpload from '../components/ResumeUpload.jsx';
import Recommendations from '../components/Recommendations.jsx';
import { useApp } from '../context/AppContext.jsx';

export default function HomePage() {
  const { recommendationData } = useApp();

  function handleResult() {
    requestAnimationFrame(() => {
      document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' });
    });
  }

  return (
    <>
      <Hero />
      <Categories />
      <ResumeUpload onResult={handleResult} />
      <Recommendations data={recommendationData} />
      <section id="about" className="shell section">
        <div className="about">
          <span className="kicker">THE IDEA BEHIND BEYOUND.</span>
          <h2>
            More than a degree.
            <br />
            <em>More than a resume.</em>
          </h2>
          <p>
            Find your people, discover your strengths, and explore real opportunities with AI Engine
            2.1 intelligence.
          </p>
          <div className="hero-cta-row center-row">
            <Link className="btn" to="/onboarding">
              Start your journey ↗
            </Link>
            <Link className="btn btn-outline-dark" to="/about">
              Learn about BEYOND
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
