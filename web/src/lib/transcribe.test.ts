import { afterEach, describe, expect, it, vi } from 'vitest';

const { transcribeOffline, offlineAllowed } = vi.hoisted(() => ({ transcribeOffline: vi.fn(), offlineAllowed: vi.fn(async () => true) }));
vi.mock('./offlineAsr', () => ({ modelState: async () => 'ready', transcribeOffline, offlineAllowed }));
vi.mock('./tts', () => ({ markActivity: () => {} }));
vi.mock('./backup', () => ({ blobToB64: async () => 'AAAA' })); // no FileReader in the test runner
import { TranscribeError, transcribeBlob } from './transcribe';

const blob = () => new Blob([new Uint8Array(2000)]);
const setOnline = (onLine: boolean) => vi.stubGlobal('navigator', { onLine });

describe('which model transcribes', () => {
  afterEach(() => { vi.restoreAllMocks(); vi.unstubAllGlobals(); transcribeOffline.mockReset(); });

  it('online with the server down: an error to retry, not the phone model', async () => {
    setOnline(true);
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('failed')));
    await expect(transcribeBlob(blob(), ['ta'])).rejects.toBeInstanceOf(TranscribeError);
    expect(transcribeOffline).not.toHaveBeenCalled();
  });

  it('no network at all: the phone model, without trying the server', async () => {
    setOnline(false);
    const fetch = vi.fn();
    vi.stubGlobal('fetch', fetch);
    transcribeOffline.mockResolvedValue({ text: 'வணக்கம்', engine: 'device' });
    await expect(transcribeBlob(blob(), ['ta'])).resolves.toMatchObject({ engine: 'device' });
    expect(fetch).not.toHaveBeenCalled();
  });

  it('offline but the person said "not now": no connection, not the phone model', async () => {
    setOnline(false);
    offlineAllowed.mockResolvedValueOnce(false);
    await expect(transcribeBlob(blob(), ['ta'])).rejects.toMatchObject({ kind: 'network' });
    expect(transcribeOffline).not.toHaveBeenCalled();
  });
});

describe('the engine chosen in Settings', () => {
  afterEach(() => { vi.unstubAllGlobals(); });

  it('goes with every transcription request', async () => {
    const { updateSettings } = await import('./store');
    setOnline(true);
    const fetch = vi.fn().mockResolvedValue(new Response(JSON.stringify({ text: 'vanakkam', engine: 'local', words: [], silent: false, detectedLanguage: 'ta' })));
    vi.stubGlobal('fetch', fetch);
    updateSettings({ privacy: 'standard', speechEngine: 'whisper' });
    await transcribeBlob(blob(), ['ta']);
    expect(JSON.parse(fetch.mock.calls[0][1].body).engine).toBe('whisper');
  });
});
