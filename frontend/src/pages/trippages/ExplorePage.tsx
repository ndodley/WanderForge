import { TripGrid } from '../../components/trips/TripGrid'
import { useExploreTrips } from '../../hooks/trips/useExploreTrips'

export function ExplorePage() {
  const { data, loading, error } = useExploreTrips()

  return (
    <section className="flex flex-col gap-6">
      <div>
        <h1 className="page-title">Explore</h1>
        <p className="mt-1 text-slate-500">Public trips shared by WanderForge travelers.</p>
      </div>

      <TripGrid
        trips={data}
        loading={loading}
        error={error}
        showOwner
        empty={{ title: 'Nothing to explore yet', text: 'When travelers make their trips public, they appear here.' }}
      />
    </section>
  )
}
