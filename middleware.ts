import { NextRequest, NextResponse } from 'next/server'

// Password-protects every page and API route when APP_PASSWORD is set.
// The API routes create runs that spend API credit, so a public deployment
// should always set it. Locally it can stay unset.
const APP_PASSWORD = process.env.APP_PASSWORD ?? ''
const APP_USER = process.env.APP_USER ?? 'admin'

function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false
  let diff = 0
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i)
  return diff === 0
}

export function middleware(req: NextRequest) {
  if (!APP_PASSWORD) return NextResponse.next()

  const header = req.headers.get('authorization') ?? ''
  if (header.startsWith('Basic ')) {
    try {
      const decoded = atob(header.slice(6))
      const sep = decoded.indexOf(':')
      const user = decoded.slice(0, sep)
      const pass = decoded.slice(sep + 1)
      if (sep > -1 && safeEqual(user, APP_USER) && safeEqual(pass, APP_PASSWORD)) {
        return NextResponse.next()
      }
    } catch {
      // fall through to 401
    }
  }

  return new NextResponse('Authentication required', {
    status: 401,
    headers: { 'WWW-Authenticate': 'Basic realm="AI Visibility Tracker"' },
  })
}

export const config = {
  matcher: ['/((?!_next/static|_next/image|favicon.ico).*)'],
}
