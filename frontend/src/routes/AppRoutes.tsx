import { Route, Routes } from 'react-router'
import { ProtectedRoute } from '../auth/ProtectedRoute'
import { Layout } from '../components/common/Layout'
import { HomePage } from '../pages/HomePage'
import { LoginPage } from '../pages/loginpages/LoginPage'
import { RegisterPage } from '../pages/loginpages/RegisterPage'
import { MyFavoritesPage } from '../pages/mypages/MyFavoritesPage'
import { MyGuidesPage } from '../pages/mypages/MyGuidesPage'
import { MyTripsPage } from '../pages/mypages/MyTripsPage'
import { NotFoundPage } from '../pages/NotFoundPage'
import { ExplorePage } from '../pages/trippages/ExplorePage'
import { PlanTripPage } from '../pages/trippages/PlanTripPage'
import { TripDetailPage } from '../pages/trippages/TripDetailPage'

/** Every URL in the app and the page it shows. */
export function AppRoutes() {
  return (
    <Routes>
      <Route element={<Layout />}>
        {/* Public pages */}
        <Route index element={<HomePage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />

        {/* Pages that need a logged-in user */}
        <Route element={<ProtectedRoute />}>
          <Route path="explore" element={<ExplorePage />} />
          <Route path="plan" element={<PlanTripPage />} />
          <Route path="trips/:id" element={<TripDetailPage />} />
          <Route path="my-trips" element={<MyTripsPage />} />
          <Route path="favorites" element={<MyFavoritesPage />} />
          <Route path="my-guides" element={<MyGuidesPage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
