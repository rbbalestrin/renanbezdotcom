import { PageHead } from '../components/Head'

export default function Index() {
  return (
    <PageHead
      title="Renan Bez"
      description="Explore the voxel library of Renan Bez, a software developer and two-time national robotics champion from Brazil."
      path="/"
    />
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
