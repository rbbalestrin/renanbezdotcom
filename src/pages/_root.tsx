import type { ReactNode } from 'react'

const noScriptCss =
  '#directory{clip-path:none!important;pointer-events:auto!important;opacity:1!important}#directory .sound{display:none}'

export default function Root({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <meta name="theme-color" content="#263461" />
        <noscript>
          <style dangerouslySetInnerHTML={{ __html: noScriptCss }} />
        </noscript>
      </head>
      <body>{children}</body>
    </html>
  )
}
