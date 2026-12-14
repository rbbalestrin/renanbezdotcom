import { PageHead } from '../components/Head'
import { mdxComponents } from '../components/Mdx'
import Notes from '../content/books.mdx'

export default function Page() {
  return (
    <>
      <PageHead
        title="Bookshelf · Renan Bez"
        description="Books behind the questions Renan Bez keeps coming back to: Darcy Ribeiro, Nietzsche, Confucius, and the Tao Te Ching."
        path="/books"
      />
      <Notes components={mdxComponents} />
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
