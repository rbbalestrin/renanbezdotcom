import type { ReactNode } from 'react'
import { Home } from '../components/Home'
import '../style.css'

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <>
      <link rel="icon" href="/favicon.svg" />
      <Home>{children}</Home>
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
