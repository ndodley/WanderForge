import { Link } from 'react-router'
import { TripGrid } from '../../components/trips/TripGrid'
import { useMyFavorites } from '../../hooks/trips/useMyFavorites'

export function MyFavoritesPage() {
  const { data, loading, error } = useMyFavorites()

  return (
    <section className="flex flex-col gap-6">
      <div>
        <h1 className="page-title">Favorites</h1>
        <p className="mt-1 text-slate-500">Trips you saved with ♥.</p>
      </div>

      <TripGrid
        trips={data}
        loading={loading}
        error={error}
        showOwner
        empty={{
          title: 'No favorites yet',
          text: 'Open any trip and click ♥ Favorite to save it here.',
          action: (
            <Link to="/explore" className="btn">
              Explore trips
            </Link>
          ),
        }}
      />
    </section>
  )
}
