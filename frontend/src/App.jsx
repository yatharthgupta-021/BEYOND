import { useEffect } from 'react';
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom';
import { AppProvider } from './context/AppContext.jsx';
import Navbar from './components/Navbar.jsx';
import Footer from './components/Footer.jsx';
import ErrorBoundary from './components/ErrorBoundary.jsx';
import HomePage from './pages/HomePage.jsx';
import DiscoverPage from './pages/DiscoverPage.jsx';
import OpportunityDetailPage from './pages/OpportunityDetailPage.jsx';
import AboutPage from './pages/AboutPage.jsx';
import OnboardingPage from './pages/OnboardingPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import SavedPage from './pages/SavedPage.jsx';
import ProfilePage from './pages/ProfilePage.jsx';
import SkillPassportPage from './pages/SkillPassportPage.jsx';
import CareerDiscoveryPage from './pages/CareerDiscoveryPage.jsx';
import FutureFitPage from './pages/FutureFitPage.jsx';
import OpportunityUnlockPage from './pages/OpportunityUnlockPage.jsx';
import LearningRoadmapPage from './pages/LearningRoadmapPage.jsx';
import ResumeAdvisorPage from './pages/ResumeAdvisorPage.jsx';
import './App.css';

function ScrollToTop() {
  const { pathname, hash } = useLocation();
  useEffect(() => {
    if (hash) {
      const target = document.getElementById(hash.slice(1));
      if (target) {
        target.scrollIntoView({ behavior: 'smooth' });
        return;
      }
    }
    window.scrollTo(0, 0);
  }, [pathname, hash]);
  return null;
}

export default function App() {
  return (
    <BrowserRouter>
      <AppProvider>
        <ScrollToTop />
        <div className="app-frame">
          <Navbar />
          <main className="app-main">
            <ErrorBoundary>
              <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/discover" element={<DiscoverPage />} />
              <Route
                path="/internships"
                element={
                  <DiscoverPage
                    defaultType="Internship"
                    pageTitle="Internships"
                    pageSubtitle="Get industry-ready with curated internship opportunities."
                  />
                }
              />
              <Route
                path="/jobs"
                element={
                  <DiscoverPage
                    defaultType="Job"
                    pageTitle="Jobs"
                    pageSubtitle="Entry-level and graduate job opportunities."
                  />
                }
              />
              <Route
                path="/hackathons"
                element={
                  <DiscoverPage
                    defaultType="Hackathon"
                    pageTitle="Hackathons"
                    pageSubtitle="Build something real in competitive sprint events."
                  />
                }
              />
              <Route
                path="/scholarships"
                element={
                  <DiscoverPage
                    defaultType="Scholarship"
                    pageTitle="Scholarships"
                    pageSubtitle="Fund your ambitions with academic and STEM grants."
                  />
                }
              />
              <Route
                path="/workshops"
                element={
                  <DiscoverPage
                    defaultType="Workshop"
                    pageTitle="Workshops"
                    pageSubtitle="Learn directly from practitioners and mentors."
                  />
                }
              />
              <Route path="/opportunities/:id" element={<OpportunityDetailPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="/onboarding" element={<OnboardingPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/saved" element={<SavedPage />} />
              <Route path="/profile" element={<ProfilePage />} />
              <Route path="/skill-passport" element={<SkillPassportPage />} />
              <Route path="/career-discovery" element={<CareerDiscoveryPage />} />
              <Route path="/future-fit" element={<FutureFitPage />} />
              <Route path="/opportunity-unlock" element={<OpportunityUnlockPage />} />
              <Route path="/learning-roadmap" element={<LearningRoadmapPage />} />
              <Route path="/resume-advisor" element={<ResumeAdvisorPage />} />
              <Route path="*" element={<HomePage />} />
              </Routes>
            </ErrorBoundary>
          </main>
          <Footer />
        </div>
      </AppProvider>
    </BrowserRouter>
  );
}
