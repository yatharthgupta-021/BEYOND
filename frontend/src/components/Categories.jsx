import { useNavigate } from 'react-router-dom';

const categories = [
  ['Internships', 'Get industry-ready.', 'briefcase', '/internships'],
  ['Hackathons', 'Build something real.', 'code', '/hackathons'],
  ['Scholarships', 'Fund your ambitions.', 'cap', '/scholarships'],
  ['Workshops', 'Learn from experts.', 'book', '/workshops'],
  ['Competitions', 'Challenge yourself.', 'trophy', '/discover?type=Competition'],
  ['Training', 'Build relevant skills.', 'layers', '/discover?type=Training'],
];

const paths = {
  briefcase: 'M3 7h18v14H3z M8 7V3h8v4 M3 13h18',
  code: 'M8 6l-6 6 6 6 M16 6l6 6-6 6 M14 3l-4 18',
  cap: 'M2 9l10-5 10 5-10 5z M6 11v6q6 5 12 0v-6 M22 9v8',
  book: 'M12 5v16 M12 5Q6 1 2 4v15q5-3 10 2 5-5 10-2V4q-4-3-10 1',
  trophy:
    'M7 3h10v8a5 5 0 0 1-10 0z M7 5H3v3q0 5 5 5 M17 5h4v3q0 5-5 5 M12 16v5 M7 21h10',
  layers: 'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
};

export default function Categories() {
  const navigate = useNavigate();

  return (
    <section id="discover" className="shell section">
      <span className="kicker">01 / EXPLORE POSSIBILITIES</span>
      <h2>There's a world outside your classroom.</h2>
      <p className="muted">
        Different ambitions. Different paths. Browse real opportunities without uploading a resume.
      </p>
      <div className="category-grid">
        {categories.map(([name, desc, icon, route], i) => (
          <button
            type="button"
            key={name}
            className={`category-card card-${i}`}
            onClick={() => navigate(route)}
          >
            <div className="card-top">
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.6"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d={paths[icon]} />
              </svg>
              <span>↗</span>
            </div>
            <div>
              <h3>{name}</h3>
              <p>{desc}</p>
            </div>
          </button>
        ))}
      </div>
    </section>
  );
}
