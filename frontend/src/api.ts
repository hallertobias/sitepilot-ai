export const sites = [ 'https://www.atlassian.com/', 'https://www.austria.info/de-at/', 'https://www.fairphone.com/' ]
type Priority = 'high' | 'medium' | 'low'
export interface Audit {
  url: string
  data: {title: string | null; meta_description: string | null; h1_count: number; image_count: number; images_without_alt: number}
  issues: {category: string; severity: Priority; message: string}[]
  broken_links: {url: string; status: number}[]
  pagespeed: {
    error?: string
    scores?: Record<string, number>
    metrics?: Record<string, string | null>
  }
}
export interface Report {
  summary: string
  strengths: string[]
  recommendations: {priority: Priority; category: string; problem: string; impact: string; solution: string}[]
}

export async function request<T>(route: 'analyze' | 'report', url: string): Promise<T> {
  const response = await fetch('/api/' + route, {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({url}),
    signal: AbortSignal.timeout(210000)
  })
  const body = await response.json().catch(() => null)
  if (response.status === 429) throw new Error('Das API Limit ist erreicht. Versuche es später erneut.')
  if (!response.ok || !body) {
    throw new Error(typeof body?.detail === 'string' ? body.detail : 'Anfrage fehlgeschlagen. Prüfe FastAPI auf Port 8000 und die Serverlogs.')
  }
  return body
}
