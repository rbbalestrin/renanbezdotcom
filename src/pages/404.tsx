import { PageHead } from '../components/Head'
import { mdxComponents } from '../components/Mdx'
import Notes from '../content/missing.mdx'

export default function Page() {
  return (
    <>
      <PageHead
        title="404 · Renan Bez"
        description="Page not found in Renan Bez’s voxel library."
        noindex
      />
      <Notes components={mdxComponents} />
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
