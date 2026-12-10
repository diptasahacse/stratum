import nextra from 'nextra'

// Nextra reads Markdown/MDX pages from ./content (see content/_meta.js for the sidebar order).
const withNextra = nextra({
  search: { codeblocks: false },
  defaultShowCopyCode: true
})

export default withNextra({
  reactStrictMode: true
})
