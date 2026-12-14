import { places } from '../components/places'

export default function Page() {
  return (
    <>
      <title>What I use · Renan Bez</title>
      <meta name="description" content="My desk and home server." />
      <meta httpEquiv="refresh" content={'0;url=' + places.uses.path} />
      <link rel="canonical" href={places.uses.path} />
      <h1 id="panel-title">What I use</h1>
      <a href={places.uses.path}>Open my gear list</a>
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
