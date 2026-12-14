import type { AnchorHTMLAttributes, HTMLAttributes } from 'react'
import { Link } from 'waku/router/client'

type InternalRoute = '/' | '/about' | '/works' | '/books' | '/uses' | '/404'
const INTERNAL_ROUTES = new Set<string>(['/', '/about', '/works', '/books', '/uses', '/404'])

function MdxHeading(props: HTMLAttributes<HTMLHeadingElement>) {
  return <h1 id="panel-title" {...props} />
}

function MdxAnchor({ href, children, ...rest }: AnchorHTMLAttributes<HTMLAnchorElement>) {
  if (href && INTERNAL_ROUTES.has(href)) {
    return (
      <Link to={href as InternalRoute} {...rest}>
        {children}
      </Link>
    )
  }
  if (href && /^https?:\/\//.test(href)) {
    return (
      <a href={href} target="_blank" rel="noopener noreferrer" {...rest}>
        {children}
      </a>
    )
  }
  return (
    <a href={href} {...rest}>
      {children}
    </a>
  )
}

export const mdxComponents = {
  h1: MdxHeading,
  a: MdxAnchor,
}
