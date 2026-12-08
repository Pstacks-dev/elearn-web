const prefaceOrOcrPattern = /\b(?:preface|ocr)\b/i;
const sourceHeadingPattern = /^\s*(?:[-*|#=]+\s*)*(?:(?:category|file|image)\s*:\s*)?(?:wikipedia|wikiversity|wikibooks|wikimedia)\s*(?::|[-—=])/i;
const sourceCategoryPattern = /^\s*(?:category|file|image)\s*:.*\b(?:wikipedia|wikiversity|wikibooks|wikimedia)\b/i;
const sourceCreditPattern = /^\s*(?:[|#*-]\s*)?(?:media related to|has related information at|(?:image\s+)?credit\s*[:(]|source\s*[:(]).*\b(?:wikipedia|wikiversity|wikibooks|wikimedia)\b/i;
const ocrSourceLinePattern = /^\s*.*\bocr\b.*(?:syllabus|endorsed|textbook|book|source)\b.*$/i;

export function isPrefaceOrOcrItem(value: unknown): boolean {
  return typeof value === "string" && prefaceOrOcrPattern.test(value);
}

export function cleanThirdPartyReferences(value: string): string {
  return value
    .split(/\r?\n/)
    .filter((line) =>
      !sourceHeadingPattern.test(line) &&
      !sourceCategoryPattern.test(line) &&
      !sourceCreditPattern.test(line),
    )
    .join("\n")
    .replace(/https?:\/\/(?:[\w-]+\.)*(?:wikipedia|wikiversity|wikibooks|wikimedia)\.[^\s)\]]+/gi, "")
    .replace(/\s*\([^)]*\b(?:credit|image credit)\b[^)]*\b(?:wikipedia|wikimedia)\b[^)]*\)/gi, "")
    .replace(/the simple english wikipedia/gi, "the Simple English encyclopedia")
    .replace(/simple english wikipedia/gi, "Simple English encyclopedia")
    .replace(/\bwikipedia(['’]s)?\b/gi, (_match, suffix: string | undefined) =>
      `online encyclopedia${suffix ? "'s" : ""}`,
    )
    .replace(/\bwikiversity\b/gi, "online learning resource")
    .replace(/\bwikibooks\b/gi, "open textbook library")
    .replace(/\bwikimedia(?:\s+commons)?\b/gi, "image archive")
    .replace(/\bwatermark\b/gi, "")
    .replace(/[ \t]{2,}/g, " ")
    .replace(/[ \t]+([.,;:!?])/g, "$1");
}

export function cleanCourseMaterial(value: string): string {
  return cleanThirdPartyReferences(value)
    .split(/\r?\n/)
    .filter((line) => !ocrSourceLinePattern.test(line))
    .join("\n")
    .replace(/\bocr\b/gi, "")
    .replace(/[ \t]{2,}/g, " ")
    .trim();
}

