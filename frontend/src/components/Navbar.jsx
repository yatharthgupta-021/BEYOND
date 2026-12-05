export default function Navbar() {
  return (
    <header className="navbar">
      <div className="nav-inner">
        <a className="brand" href="#home" aria-label="Beyound home">
          <img src="/beyound.png" alt="beyound. — There's more to you" />
        </a>

        <nav aria-label="Main navigation">
          <a href="#home">Home</a>
          <a href="#discover">Discover</a>
          <a href="#about">About us</a>
        </nav>

        <a className="btn" href="#match">
          Get started ↗
        </a>
      </div>
    </header>
  );
}
