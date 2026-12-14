import { PageHead } from '../components/Head'
import { mdxComponents } from '../components/Mdx'
import Notes from '../content/works.mdx'

export default function Page() {
  return (
    <>
      <PageHead
        title="Work · Renan Bez"
        description="Selected software projects by Renan Bez, including Hector, Livros Lidos, Portuguese RAG fact-checking, Umamusume, and MNIST from scratch."
        path="/works"
      />
      <Notes components={mdxComponents} />
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
