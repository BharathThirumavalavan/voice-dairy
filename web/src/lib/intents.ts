// Spoken replies in English and the 7 detected Indian languages (own script or English letters) -> a small set of intents.
export type Intent = 'yes' | 'no' | 'again' | 'edit' | 'skip' | 'english' | 'native' | 'dontSave';

const WORDS: Record<Exclude<Intent, 'dontSave'>, string[]> = {
  yes: ['yes', 'yeah', 'yep', 'yup', 'correct', 'right', 'ok', 'okay', 'sure', 'fine', 'save', 'perfect', 'aamaa', 'aama', 'amaa', 'amam', 'aam', 'sari', 'seri', 'haan', 'ஆமா', 'ஆமாம்', 'ஆம்', 'சரி', 'சேமி',
    'haa', 'han', 'हाँ', 'हां', 'avunu', 'sare', 'అవును', 'సరే', 'haudu', 'ಹೌದು', 'ಸರಿ', 'athe', 'sheri', 'shari', 'അതെ', 'ശരി', 'hyan', 'hya', 'হ্যাঁ', 'ঠিক', 'ho', 'hoy', 'होय'],
  no: ['no', 'nope', 'nah', 'wrong', 'illa', 'illai', 'illay', 'venam', 'vendam', 'venaam', 'vendaam', 'nahi', 'இல்லை', 'இல்ல', 'வேண்டாம்', 'வேணாம்', 'தவறு',
    'na', 'naa', 'nahin', 'नहीं', 'ledu', 'vaddu', 'లేదు', 'వద్దు', 'beda', 'ಇಲ್ಲ', 'ಬೇಡ', 'alla', 'venda', 'না', 'nako', 'नाही', 'नको'],
  again: ['again', 'repeat', 'redo', 'record', 'marubadiyum', 'marupadiyum', 'thirumba', 'மறுபடி', 'திரும்ப', 'மீண்டும்'],
  edit: ['edit', 'change', 'fix', 'maathu', 'thiruthu', 'திருத்து', 'மாற்று', 'बदलो', 'बदलें', 'ಬದಲಿಸು', 'ಬದಲಿಸಿ', 'మార్చు', 'మార్చండి'],
  skip: ['skip', 'next', 'pass', 'nothing', 'later', 'thavir', 'அடுத்த', 'தவிர்', 'छोड़ो', 'छोड़ें', 'ಬಿಡು', 'ಬಿಟ್ಟುಬಿಡಿ', 'వదిలేయి', 'వదిలేయండి'],
  english: ['english', 'inglish', 'ஆங்கிலம்', 'இங்கிலீஷ்', 'इंग्लिश', 'अंग्रेज़ी', 'अंग्रेजी', 'ಇಂಗ್ಲಿಷ್', 'ఇంగ్లీష్'],
  native: ['tamil', 'thamizh', 'tamizh', 'தமிழ்', 'hindi', 'telugu', 'kannada', 'bengali', 'marathi'],
};

const SAVE = ['save', 'சேமி'];
const REFUSALS = ['not', 'dont', 'doesnt', 'isnt', 'wont', 'never', 'mat', 'மாட்டே', 'காதே', 'காதீ', 'मत', 'చేయకు', 'చేయకండి', 'యొద్దు', 'cheyaku', 'cheyakandi', 'cheyyaku', 'cheyyakandi',
  'cheyyaruthu', 'രുത്', 'വേണ്ട', 'അല്ല', 'ഇല്ല'];
const ROMAN_REFUSAL = /^(pann|seyy)a+(dh|th)[aei][a-z]*$|bed[ai]$/;

const latin = /^[a-z]+$/;

export function intentOf(text: string | null | undefined, allowed: Intent[]): Intent | null {
  if (!text) return null;
  const t = text.toLowerCase().replace(/['’]/g, '').replace(/[.,!?।"“”]/g, ' ');
  const tokens = new Set(t.split(/\s+/).filter(Boolean));
  // Native words match inside a longer word (Tamil suffixes), except very short ones like na that hide in other words.
  const says = (w: string) => tokens.has(w) || (!latin.test(w) && w.length > 2 && t.includes(w));
  const intent = allowed.find((i): i is Exclude<Intent, 'dontSave'> => i !== 'dontSave' && WORDS[i].some(says));
  const refuses = [...WORDS.no, ...REFUSALS].some(says) || [...tokens].some((w) => ROMAN_REFUSAL.test(w));
  if (intent !== 'yes' || !refuses) return intent ?? null;
  const agrees = WORDS.yes.some((w) => !SAVE.includes(w) && says(w));
  return !agrees && allowed.includes('dontSave') ? 'dontSave' : null;
}
