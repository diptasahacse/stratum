import { Footer, Layout, Navbar } from 'nextra-theme-docs'
import { Banner, Head } from 'nextra/components'
import { getPageMap } from 'nextra/page-map'
import 'nextra-theme-docs/style.css'

export const metadata = {
  title: {
    default: 'Stratum: documentation-first agentic development',
    template: '%s · Stratum'
  },
  description:
    'Stratum is a tool-independent, approval-gated workflow for building and evolving enterprise systems with AI agents.'
}

const banner = (
  <Banner storageKey="stratum-0.4">
    Stratum 0.4: install in any AI tool - Claude Code, Codex, Command Code, Gemini CLI, Copilot, Cursor and more.
  </Banner>
)

const navbar = (
  <Navbar
    logo={
      <span style={{ fontWeight: 700, letterSpacing: '-0.02em' }}>
        Stratum <span style={{ fontWeight: 400, opacity: 0.6 }}>docs</span>
      </span>
    }
  />
)

const footer = <Footer>MIT {new Date().getFullYear()} · Stratum workflow</Footer>

export default async function RootLayout({ children }) {
  return (
    <html lang="en" dir="ltr" suppressHydrationWarning>
      <Head />
      <body>
        <Layout
          banner={banner}
          navbar={navbar}
          pageMap={await getPageMap()}
          docsRepositoryBase="https://github.com/diptasahacse/stratum/tree/main/docs-site"
          editLink="Edit this page"
          sidebar={{ defaultMenuCollapseLevel: 1 }}
          footer={footer}
        >
          {children}
        </Layout>
      </body>
    </html>
  )
}
