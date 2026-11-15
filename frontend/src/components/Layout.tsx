import { Outlet } from 'react-router'
import { Navbar } from './Navbar'

/** Shared page frame: navbar on top, the current page below. */
export function Layout() {
  return (
    <>
      <Navbar />
      <main className="container">
        <Outlet />
      </main>
    </>
  )
}
