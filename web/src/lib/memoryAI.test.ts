import { describe, expect, it, test } from 'vitest';
import { analyze, answer, parseRange, summarize } from './memoryAI';
import type { Memory } from './types';

const NOW = new Date(2026, 10, 29, 20, 0); // Sun 29 Nov 2026

function mem(id: string, date: Date, text: string): Memory {
  return {
    id, createdAt: date.toISOString(), memoryDate: date.toISOString(), language: 'ta', originalTranscript: text,
    transcriptStatus: 'confirmed', engine: 'typed', followUps: [], ai: analyze(text), favourite: false,
  };
}

describe('analyze', () => {
  it('understands the Tanglish example from the spec', () => {
    const ai = analyze('Today office la romba nalla day. My team appreciated my presentation.');
    expect(ai.category).toBe('work');
    expect(ai.emotions).toEqual(expect.arrayContaining(['happy', 'proud']));
    expect(ai.title).toBe('A Proud Day at Work');
    expect(ai.place).toBeNull(); // not mentioned, never guessed
  });

  it('suggests capitalised names but not sentence starters', () => {
    expect(analyze('Called my friend Ravi today. Ravi was happy.').people).toEqual(['Ravi']);
  });
});

describe('parseRange', () => {
  it('handles English and Tamil time words', () => {
    expect(parseRange('happiest moments last month', NOW)?.from).toEqual(new Date(2026, 9, 1));
    expect(parseRange('போன வாரம் என்ன நடந்தது?', NOW)?.key).toBe('lastWeek');
    expect(parseRange('what happened this week', NOW)?.from).toEqual(new Date(2026, 10, 23));
  });
});

describe('answer', () => {
  const memories = [
    mem('work', new Date(2026, 9, 12), 'Team appreciated my work. Very happy.'),
    mem('sad', new Date(2026, 9, 20), 'Felt sad and lonely today.'),
    mem('now', new Date(2026, 10, 28), 'Family dinner with Amma, so happy.'),
  ];

  it('returns only saved memories matching range and emotion', () => {
    expect(answer('What were my happiest moments last month?', memories, NOW).matches.map((m) => m.id)).toEqual(['work']);
  });

  it('returns nothing rather than inventing a match', () => {
    expect(answer('When did I go to Goa?', memories, NOW).matches).toEqual([]);
  });

  it('matches people and free words', () => {
    expect(answer('dinner with Amma', memories, NOW).matches.map((m) => m.id)).toEqual(['now']);
  });

  describe('tags', () => {
    // As Gemini labels them: "temple" in a question filters to spiritual memories, so the temple memory is one.
    const tagged = (id: string, text: string, category: string, tags: string[]) => {
      const m = mem(id, new Date(2026, 10, 10), text);
      m.ai = { ...m.ai, category, tags };
      return m;
    };
    const diary = [
      tagged('temple', 'Amma kooda kovil ponen', 'spiritual', ['temple', 'kovil', 'கோவில்', 'amma', 'அம்மா']),
      tagged('phone', 'My grandson taught me a video call', 'family', ['grandson', 'பேரன்', 'phone', 'போன்', 'pon']),
      mem('old', new Date(2026, 10, 9), 'Went to the market'), // saved before tags: words only
    ];
    const ids = (q: string) => answer(q, diary, NOW).matches.map((m) => m.id);

    it('finds a memory asked about in another language or script', () => {
      expect(ids('When did I go to the temple?')).toEqual(['temple']);
      expect(ids('நான் எப்போ கோவிலுக்கு போனேன்?')).toEqual(['temple']); // case ending on the question word
      expect(ids('பேரன் என்ன சொல்லிக்கொடுத்தான்?')).toEqual(['phone']);
    });

    it('a short tag must match whole: "pon" (phone) does not prefix "ponnu" (girl)', () => {
      expect(ids('ponnu')).toEqual([]);
    });

    it('memories without tags are still found by their words', () => {
      expect(ids('market')).toEqual(['old']);
    });

    it('finds a memory by where it was recorded, in English or Tamil', () => {
      const walk = { ...mem('walk', new Date(2026, 10, 8), 'Evening walk with my neighbour'),
        placeNames: { at: '13.03,80.26', names: ['chennai', 'சென்னை'] } };
      const where = (q: string) => answer(q, [...diary, walk], NOW).matches.map((m) => m.id);
      expect(where('What did I do in Chennai?')).toEqual(['walk']);
      expect(where('சென்னையில என்ன பண்ணேன்?')).toEqual(['walk']); // case ending on the place name
    });

    it('a kind guessed from the question never drops a memory whose tags match', () => {
      // "doctor" makes the question about health; this checkup was labelled daily, but its tags still find it.
      const checkup = tagged('checkup', 'டாக்டர் சுகர் நார்மல்னு சொன்னாரு', 'daily', ['doctor', 'டாக்டர்', 'sugar']);
      const walk = tagged('walk', 'Morning walk', 'health', []);
      expect(answer('What did the doctor say?', [checkup, walk], NOW).matches.map((m) => m.id)).toEqual(['checkup', 'walk']);
    });

    it('a feeling guessed from the question never drops a memory whose tags match', () => {
      // "school friend" reads as nostalgic; this memory has no feeling label, but its tags still find it.
      const friend = tagged('friend', 'पुराने दोस्त रमेश से मिला', 'friends', ['friend', 'school', 'பள்ளி']);
      expect(answer('When did I meet my school friend?', [friend], NOW).matches.map((m) => m.id)).toEqual(['friend']);
    });
  });
});

describe('people with honorifics', () => {
  it('finds a name at a sentence start when followed by sir', () => {
    expect(analyze('Great day. Karthik sir also said well done.').people).toContain('Karthik');
  });
});

test('summary is left out when it would repeat most of a short memory', () => {
  expect(summarize('இன்று கோவில் போனேன். ரொம்ப பிடித்தது. நன்றி.')).toBe('');
  const long = 'Went to the temple. Met my sister. Then we had lunch at her house and talked about the old days for hours.';
  expect(summarize(long)).toBe('Went to the temple. Met my sister.');
});

describe('answer: hidden words match whole, never inside another word', () => {
  const at = (id: string, text: string, extra: Partial<Memory['ai']> = {}, placeNames?: string[]) => {
    const m = mem(id, new Date(2026, 10, 10), text);
    m.ai = { ...m.ai, ...extra };
    if (placeNames) m.placeNames = { at: '1,1', names: placeNames };
    return m;
  };

  it('"unhappy" is not a happy memory, and "prasadam" is not a sad one', () => {
    const unhappy = at('unhappy', 'I was so unhappy today', { emotions: ['sad'] });
    const temple = at('temple', 'kovil la prasadam saapten', { emotions: ['calm'] });
    expect(answer('When was I happy?', [unhappy, temple], NOW).matches.map((m) => m.id)).toEqual([]);
    expect(answer('When was I sad?', [temple], NOW).matches.map((m) => m.id)).toEqual([]);
  });

  it('a town name is not found by a word inside it', () => {
    const nagar = at('nagar', 'Bought vegetables', {}, ['anna nagar', 'chennai']);
    expect(answer('When did I meet anna?', [nagar], NOW).matches).toEqual([]);
    expect(answer('What did I do in chennai?', [nagar], NOW).matches.map((m) => m.id)).toEqual(['nagar']);
  });
});
