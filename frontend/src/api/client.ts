let csrfToken = ''

const DOCX = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'

export function setCsrfToken(token: string): void {
  csrfToken = token
}

export class ApiError extends Error {
  code: string
  status: number
  constructor(code: string, status: number) {
    super(code)
    this.code = code
    this.status = status
  }
}

export async function api<T>(method: string, path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  // Un fichier part tel quel, le reste en JSON.
  const file = body instanceof Blob ? body : undefined
  if (file) headers['Content-Type'] = file.type || ('name' in file && String(file.name).endsWith('.docx') ? DOCX : 'application/pdf')
  else if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (method !== 'GET' && csrfToken) headers['X-CSRF-Token'] = csrfToken
  let response: Response
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers,
      body: file ?? (body === undefined ? undefined : JSON.stringify(body)),
    })
  } catch {
    throw new ApiError('network', 0)
  }
  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  // Un 413 sans corps JSON vient du serveur web, pas de l'API : le fichier est trop gros.
  if (!response.ok) throw new ApiError(data?.error?.code ?? (response.status === 413 ? 'resource_too_large' : 'generic'), response.status)
  return data as T
}
