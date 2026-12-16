import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import './index.css'
import App from './App.jsx'
import RestaurantsPage from './RestaurantsPage.jsx'
import AuthPage from './AuthPage.jsx'
import RestaurantDetailPage from './RestaurantDetailPage.jsx'
import ComparePage from './ComparePage.jsx'
import CampaignsPage from './CampaignsPage.jsx'
import SearchPage from './SearchPage.jsx'
import ProfilePage from './ProfilePage.jsx'
import FeedbackPage from './FeedbackPage.jsx'
import BusinessPage from './BusinessPage.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<App />} />
        <Route path="/restoranlar" element={<RestaurantsPage />} />
        <Route path="/giris" element={<AuthPage />} />
        <Route path="/restoran/:id" element={<RestaurantDetailPage />} />
        <Route path="/karsilastirma" element={<ComparePage />} />
        <Route path="/kampanyalar" element={<CampaignsPage />} />
        <Route path="/ara" element={<SearchPage />} />
        <Route path="/profil" element={<ProfilePage />} />
        <Route path="/sorun-bildir" element={<FeedbackPage />} />
        <Route path="/isletme" element={<BusinessPage />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
)