import { PageHead } from '../components/Head'
import { mdxComponents } from '../components/Mdx'
import Notes from '../content/uses.mdx'

export default function Page() {
  return (
    <>
      <PageHead
        title="Uses · Renan Bez"
        description="Desk hardware, Neovim on Arch Linux, homelab rack, headphones, and handhelds used by Renan Bez."
        path="/uses"
      />
      <Notes components={mdxComponents} />
    </>
  )
}
export const getConfig = async () => ({ render: 'static' }) as const
