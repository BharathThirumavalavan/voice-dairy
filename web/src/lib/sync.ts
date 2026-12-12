import type { WriterReply } from './diaryApi';
import type { Memory } from './types';

export type Privacy = NonNullable<import('./types').Settings['privacy']>;

export type SwitchResult = { ok: true } | { ok: false; reason: 'offline' | 'storage' | 'server' };

export async function choosePrivacy(_next: Privacy): Promise<SwitchResult> {
  throw new Error('not built yet');
}

export async function flushChanges(): Promise<boolean> {
  throw new Error('not built yet');
}

export async function applyWriterReply(_reply: WriterReply): Promise<void> {
  throw new Error('not built yet');
}

export async function attachVoice(_memoryId: string, _voice: { blob: Blob; durationSec: number }): Promise<Memory> {
  throw new Error('not built yet');
}
