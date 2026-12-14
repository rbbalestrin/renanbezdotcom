const SITE_ORIGIN = 'https://renanbez.com'
const OG_IMAGE = `${SITE_ORIGIN}/og.png`
const OG_ALT = 'Voxel library of Renan Bez beside a glowing fireplace with his Shih Tzu and wind-up robot'

type HeadProps = {
  title: string
  description: string
  path?: string
  noindex?: boolean
}

export function PageHead({ title, description, path, noindex }: HeadProps) {
  const canonical = path ? `${SITE_ORIGIN}${path}` : undefined
  return (
    <>
      <title>{title}</title>
      <meta name="description" content={description} />
      {canonical && <link rel="canonical" href={canonical} />}
      {noindex && <meta name="robots" content="noindex" />}
      <meta property="og:site_name" content="Renan Bez" />
      <meta property="og:type" content="website" />
      <meta property="og:title" content={title} />
      <meta property="og:description" content={description} />
      {canonical && <meta property="og:url" content={canonical} />}
      <meta property="og:image" content={OG_IMAGE} />
      <meta property="og:image:width" content="1200" />
      <meta property="og:image:height" content="630" />
      <meta property="og:image:alt" content={OG_ALT} />
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={title} />
      <meta name="twitter:description" content={description} />
      <meta name="twitter:image" content={OG_IMAGE} />
      <meta name="twitter:image:alt" content={OG_ALT} />
    </>
  )
}
