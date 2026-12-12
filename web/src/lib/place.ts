import { apiUrl } from './api';

/** "Bengaluru, Karnataka" for a point, in the app's language; null when offline or the server finds no city. */
export async function placeName(lat: number, lon: number, lang: string): Promise<string | null> {
  try {
    const res = await fetch(apiUrl('/api/place'), {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ lat, lon, lang }),
      signal: AbortSignal.timeout(10000),
    });
    return res.ok ? ((await res.json()).name ?? null) : null;
  } catch {
    return null;
  }
}
