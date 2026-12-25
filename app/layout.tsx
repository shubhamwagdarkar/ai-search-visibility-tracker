import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import Link from 'next/link'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'AI Search Visibility Tracker',
  description: 'Track how your brand appears in AI search engines vs competitors',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={inter.className}>
        <nav className="bg-white border-b border-gray-200">
          <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
            <Link href="/" className="text-lg font-semibold text-indigo-600">
              AI Visibility
            </Link>
            <div className="flex gap-6 text-sm font-medium">
              <Link href="/" className="text-gray-500 hover:text-gray-900 transition-colors">
                Setup
              </Link>
              <Link href="/run" className="text-gray-500 hover:text-gray-900 transition-colors">
                Run
              </Link>
              <Link href="/dashboard" className="text-gray-500 hover:text-gray-900 transition-colors">
                Dashboard
              </Link>
              <Link href="/experiments" className="text-gray-500 hover:text-gray-900 transition-colors">
                Experiments
              </Link>
            </div>
          </div>
        </nav>
        <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  )
}
