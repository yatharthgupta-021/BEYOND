import { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { useApp } from '../context/AppContext.jsx';

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { savedItems } = useApp();

  const closeMenu = () => setMenuOpen(false);

  return (
    <header className="navbar">
      <div className="nav-inner">
        <Link className="brand" to="/" aria-label="Beyound home" onClick={closeMenu}>
          <img src="/beyound.png" alt="beyound. — There's more to you" />
        </Link>

        <nav className="desktop-nav" aria-label="Main navigation">
          <NavLink to="/" end>
            Home
          </NavLink>
          <NavLink to="/discover">Discover</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
          <NavLink to="/saved">
            Saved{savedItems.length > 0 ? ` (${savedItems.length})` : ''}
          </NavLink>
          <NavLink to="/about">About us</NavLink>
        </nav>

        <div className="nav-actions">
          <Link className="nav-profile-link" to="/profile">
            Profile
          </Link>
          <Link className="btn" to="/onboarding" onClick={closeMenu}>
            Get started ↗
          </Link>
          <button
            type="button"
            className="nav-menu-toggle"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((prev) => !prev)}
          >
            {menuOpen ? '✕' : '☰'}
          </button>
        </div>
      </div>

      {menuOpen && (
        <nav className="mobile-nav" aria-label="Mobile navigation">
          <NavLink to="/" end onClick={closeMenu}>
            Home
          </NavLink>
          <NavLink to="/discover" onClick={closeMenu}>
            Discover opportunities
          </NavLink>
          <NavLink to="/internships" onClick={closeMenu}>
            Internships
          </NavLink>
          <NavLink to="/hackathons" onClick={closeMenu}>
            Hackathons
          </NavLink>
          <NavLink to="/scholarships" onClick={closeMenu}>
            Scholarships
          </NavLink>
          <NavLink to="/workshops" onClick={closeMenu}>
            Workshops
          </NavLink>
          <NavLink to="/dashboard" onClick={closeMenu}>
            Student Dashboard
          </NavLink>
          <NavLink to="/saved" onClick={closeMenu}>
            Saved ({savedItems.length})
          </NavLink>
          <NavLink to="/profile" onClick={closeMenu}>
            Student Profile
          </NavLink>
          <NavLink to="/about" onClick={closeMenu}>
            About us
          </NavLink>
          <Link className="btn" to="/onboarding" onClick={closeMenu}>
            Get started ↗
          </Link>
        </nav>
      )}
    </header>
  );
}
