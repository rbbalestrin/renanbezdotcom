import { PageHead } from '../components/Head'
import { mdxComponents } from '../components/Mdx'
import Notes from '../content/about.mdx'

export default function Page() {
  return (
    <>
      <PageHead
        title="About · Renan Bez"
        description="About Renan Bez, software developer from southern Brazil working on product engineering at Apta."
        path="/about"
      />
      <Notes components={mdxComponents} />
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
