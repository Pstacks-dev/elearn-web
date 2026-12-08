import { readFile, rename, writeFile } from "node:fs/promises";
import path from "node:path";
import process from "node:process";

const root = process.cwd();
const indexPath = path.join(root, "data", "nerdc-curriculum-index.json");
const courseRoot = path.join(root, "courses");
const modelName = process.env.GEMINI_ASSESSMENT_MODEL?.trim() || "gemini-3.5-flash";
const apiKey = process.env.GEMINI_API_KEY?.trim();
const concurrency = Math.max(1, Math.min(4, Number(process.env.ASSESSMENT_GENERATION_CONCURRENCY) || 2));
const termQuestionCount = 25;
const finalQuestionCount = 50;
const optionCount = 4;
const attempts = 5;
const stopWords = new Set([
  "about", "after", "among", "being", "could", "does", "during", "from",
  "have", "into", "most", "should", "their", "there", "these", "those",
  "through", "under", "using", "which", "while", "with", "would",
]);
const genericPhrases = [
  /correct analytical response option/i,
  /incorrect distractor option/i,
  /sample evaluation question/i,
  /standard evaluation query/i,
  /step-by-step application in standardized exam problems/i,
  /this unit covers key principles/i,
  /all of the above/i,
  /none of the above/i,
];

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function normalizeText(value) {
  return value
    .normalize("NFKC")
    .toLocaleLowerCase()
    .replace(/https?:\/\/\S+/g, "")
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function stemSignature(value) {
  return normalizeText(value)
    .split(" ")
    .filter((word) => word.length > 2 && !stopWords.has(word))
    .slice(0, 4)
    .join(" ");
}

function sourceText(value) {
  return String(value ?? "")
    .replace(/https?:\/\/\S+/gi, "")
    .replace(/\[\[([^\]|]*?)\|([^\]]*?)\]\]/g, "$2")
    .replace(/\[\[([^\]]*?)\]\]/g, "$1")
    .replace(/<[^>]*>/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 2_500);
}

function lessonSources(courseModule) {
  return {
    term: courseModule.term,
    topics: courseModule.topics,
    lessons: courseModule.lessons.map((lesson) => ({
      title: lesson.title,
      topic: lesson.topic,
      content: sourceText(lesson.lesson_notes || lesson.content),
    })),
  };
}

function allQuestions(course) {
  return [
    ...(course.modules ?? []).flatMap((module) => module.test?.questions ?? []),
    ...(course.final_exam?.questions ?? []),
  ];
}

function assessmentIsComplete(course) {
  return course.modules?.length === 3 &&
    course.modules.every((module) =>
      module.test?.questions?.length === termQuestionCount &&
      module.test.questions.every((question) => question.options?.length === optionCount),
    ) &&
    course.final_exam?.questions?.length === finalQuestionCount &&
    course.final_exam.questions.every((question) => question.options?.length === optionCount);
}

function optionSchema() {
  return { type: "STRING" };
}

const questionSchema = {
  type: "OBJECT",
  properties: {
    question: { type: "STRING" },
    options: { type: "ARRAY", items: optionSchema() },
    answer: { type: "STRING" },
    explanation: { type: "STRING" },
  },
  required: ["question", "options", "answer", "explanation"],
};

const responseSchema = {
  type: "OBJECT",
  properties: {
    modules: {
      type: "ARRAY",
      items: {
        type: "OBJECT",
        properties: {
          number: { type: "INTEGER" },
          questions: { type: "ARRAY", items: questionSchema },
        },
        required: ["number", "questions"],
      },
    },
    final_exam: {
      type: "OBJECT",
      properties: { questions: { type: "ARRAY", items: questionSchema } },
      required: ["questions"],
    },
  },
  required: ["modules", "final_exam"],
};

function createPrompt(course, validationFeedback = []) {
  const source = {
    course: {
      title: course.course_title,
      subject: course.subject,
      subject_code: course.subject_code,
      class: course.class,
      stream: course.group,
    },
    modules: course.modules.map(lessonSources),
  };
  const correctionNote = validationFeedback.length
    ? `Your previous response failed these checks. Regenerate the full bank and explicitly correct every issue:\n${validationFeedback.map((issue) => `- ${issue}`).join("\n")}`
    : "";

  return `Create an original assessment bank for this Nigerian secondary-school course. Use only the supplied lesson material and NERDC topics; do not invent facts that the material does not support.

Return strict JSON matching the supplied schema. Generate exactly ${termQuestionCount} questions for each of the three numbered module tests and exactly ${finalQuestionCount} questions for the end-of-session exam. Every question must have exactly ${optionCount} distinct options, one exact correct option in "answer", and a concise teaching explanation.

Quality requirements:
- Write course-specific, age-appropriate questions grounded in the actual lessons. Each term test must assess its own term's topics; the final exam must cover all three terms.
- Make every question substantively distinct from every other question in this course. Do not reuse question stems, swap a noun into a template, or ask the same fact with different wording.
- Vary reasoning tasks: interpretation, application to Nigerian school/community contexts where relevant, classification, comparison, worked situations, and accurate recall. Do not force a context where it is irrelevant.
- Write plausible, distinct distractors based on likely misconceptions. Do not use joke answers, "all/none of the above", repeated choices, or choices that differ only by wording.
- Before returning JSON, audit every question for duplicate stems and audit all four options for distinct meaning; verify every answer exactly matches one option.
- Never include generic filler, placeholders, meta-questions about the course, unsupported facts, citations, URLs, source names, or source metadata.
- Do not repeat an exact question or option. The correct answer must match one option character-for-character.
- Keep explanations concise and educational. Avoid repetitive phrasing across questions.
- For languages, use accurate language forms and include translations in context when needed. For practical subjects, make questions specific to the actual skill and safety practices taught.

${correctionNote}

Course source material (lesson notes only; source links are intentionally excluded):
${JSON.stringify(source)}`;
}

async function discoverModel() {
  assert(apiKey, "GEMINI_API_KEY is missing. Set it in .env.local before generating assessments.");
  const response = await fetch("https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000", {
    headers: { "x-goog-api-key": apiKey },
    signal: AbortSignal.timeout(20_000),
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(`Gemini model discovery failed (${response.status}): ${payload.error?.message ?? "unknown error"}`);
  }

  const models = (payload.models ?? [])
    .filter((model) => model.supportedGenerationMethods?.includes("generateContent"))
    .map((model) => model.name?.replace(/^models\//, ""))
    .filter(Boolean);
  assert(models.includes(modelName), `Configured assessment model "${modelName}" is unavailable for generateContent.`);
  return modelName;
}

async function requestAssessment(model, course, validationFeedback) {
  const response = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-goog-api-key": apiKey,
      },
      signal: AbortSignal.timeout(240_000),
      body: JSON.stringify({
        contents: [{ role: "user", parts: [{ text: createPrompt(course, validationFeedback) }] }],
        generationConfig: {
          responseMimeType: "application/json",
          responseSchema,
          maxOutputTokens: 24_576,
        },
      }),
    },
  );
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(`Gemini generation failed (${response.status}): ${payload.error?.message ?? "unknown error"}`);
  }

  const candidate = payload.candidates?.[0];
  assert(candidate?.finishReason === "STOP", `Gemini response was incomplete (${candidate?.finishReason ?? "no finish reason"}).`);
  const text = candidate.content?.parts?.map((part) => part.text ?? "").join("");
  assert(text, "Gemini returned an empty assessment response.");
  return JSON.parse(text);
}

function validateQuestion(question, label, courseQuestionSet, globalQuestionSet, stemSet) {
  assert(question && typeof question.question === "string", `${label}: missing question text.`);
  assert(question.question.trim().split(/\s+/).length >= 7, `${label}: question is too short to assess a meaningful concept.`);
  assert(Array.isArray(question.options) && question.options.length === optionCount, `${label}: expected exactly ${optionCount} options.`);
  assert(question.options.every((option) => typeof option === "string" && option.trim().length >= 2), `${label}: an option is empty or invalid.`);
  const optionKeys = question.options.map(normalizeText);
  assert(new Set(optionKeys).size === optionCount, `${label}: options are not unique.`);
  assert(typeof question.answer === "string" && question.options.includes(question.answer), `${label}: answer must exactly match one option.`);
  assert(typeof question.explanation === "string" && question.explanation.trim().split(/\s+/).length >= 8, `${label}: explanation is missing or too thin.`);
  const text = [question.question, ...question.options, question.answer, question.explanation].join(" ");
  assert(!/https?:\/\/|source_url/i.test(text), `${label}: generated content contains a source URL or source metadata.`);
  assert(!genericPhrases.some((pattern) => pattern.test(text)), `${label}: generic filler or giveaway choice detected.`);
  const questionKey = normalizeText(question.question);
  assert(!courseQuestionSet.has(questionKey), `${label}: repeated question within this course: ${question.question}`);
  assert(!globalQuestionSet.has(questionKey), `${label}: repeated question in another course: ${question.question}`);
  const stemKey = stemSignature(question.question);
  assert(stemKey && !stemSet.has(stemKey), `${label}: repetitive question stem; revise: ${question.question}`);
  return questionKey;
}

function validateBank(course, bank, globalQuestionSet) {
  assert(Array.isArray(bank.modules) && bank.modules.length === 3, `${course.id}: response must contain three term tests.`);
  const byNumber = new Map(bank.modules.map((module) => [module.number, module]));
  const courseQuestionSet = new Set();
  const stemSet = new Set();
  const modules = course.modules.map((module) => {
    const generated = byNumber.get(module.number);
    assert(generated && Array.isArray(generated.questions), `${course.id}: missing test for ${module.term}.`);
    assert(generated.questions.length === termQuestionCount, `${course.id}: ${module.term} needs exactly ${termQuestionCount} questions.`);
    const questions = generated.questions.map((question, index) => {
      validateQuestion(question, `${course.id} ${module.term} Q${index + 1}`, courseQuestionSet, globalQuestionSet, stemSet);
      courseQuestionSet.add(normalizeText(question.question));
      stemSet.add(stemSignature(question.question));
      return question;
    });
    return { ...module, test: { ...(module.test ?? {}), questions } };
  });

  const finalQuestions = bank.final_exam?.questions;
  assert(Array.isArray(finalQuestions) && finalQuestions.length === finalQuestionCount, `${course.id}: final exam needs exactly ${finalQuestionCount} questions.`);
  const exam = finalQuestions.map((question, index) => {
    validateQuestion(question, `${course.id} final exam Q${index + 1}`, courseQuestionSet, globalQuestionSet, stemSet);
    courseQuestionSet.add(normalizeText(question.question));
    stemSet.add(stemSignature(question.question));
    return question;
  });

  return { ...course, modules, final_exam: { ...(course.final_exam ?? {}), questions: exam } };
}

async function generateForCourse(entry, model, globalQuestionSet) {
  const filePath = path.resolve(courseRoot, entry.file);
  assert(filePath.startsWith(`${courseRoot}${path.sep}`), `Unsafe course path: ${entry.file}`);
  const course = JSON.parse(await readFile(filePath, "utf8"));
  assert(course.id === entry.id, `Course file mismatch for ${entry.id}.`);
  assert(course.modules?.length === 3, `${entry.id} does not have three modules.`);

  let validationFeedback = [];
  let lastError;
  for (let attempt = 1; attempt <= attempts; attempt += 1) {
    try {
      const bank = await requestAssessment(model, course, validationFeedback);
      const updatedCourse = validateBank(course, bank, globalQuestionSet);
      const generatedKeys = allQuestions(updatedCourse).map((question) => normalizeText(question.question));
      const temporaryPath = `${filePath}.${process.pid}.tmp`;
      generatedKeys.forEach((key) => globalQuestionSet.add(key));
      try {
        await writeFile(temporaryPath, `${JSON.stringify(updatedCourse, null, 2)}\n`, "utf8");
        await rename(temporaryPath, filePath);
      } catch (error) {
        generatedKeys.forEach((key) => globalQuestionSet.delete(key));
        throw error;
      }
      return updatedCourse;
    } catch (error) {
      lastError = error;
      if (attempt === attempts || (error instanceof Error && /\((400|401|403|404)\)/.test(error.message))) break;
      validationFeedback = [...validationFeedback, error instanceof Error ? error.message : String(error)];
      const delay = Math.min(60_000, 10_000 * 2 ** (attempt - 1));
      console.warn(`${entry.id}: attempt ${attempt} failed (${error.message}); retrying in ${delay}ms.`);
      await new Promise((resolve) => setTimeout(resolve, delay));
    }
  }
  throw new Error(`${entry.id}: assessment generation failed after ${attempts} attempts: ${lastError instanceof Error ? lastError.message : String(lastError)}`);
}

async function runPool(entries, worker) {
  let cursor = 0;
  let firstError;
  const workers = Array.from({ length: Math.min(concurrency, entries.length) }, async () => {
    while (!firstError && cursor < entries.length) {
      const entry = entries[cursor];
      cursor += 1;
      try {
        const result = await worker(entry);
        console.log(`Generated ${entry.id} (${result.modules.reduce((sum, module) => sum + module.test.questions.length, 0)} term-test questions, ${result.final_exam.questions.length} exam questions).`);
      } catch (error) {
        firstError ??= error;
      }
    }
  });
  await Promise.all(workers);
  if (firstError) throw firstError;
}

async function main() {
  const args = new Set(process.argv.slice(2));
  const limitArg = process.argv.find((arg) => arg.startsWith("--limit="));
  const courseArg = process.argv.find((arg) => arg.startsWith("--course-id="));
  const allEntries = JSON.parse(await readFile(indexPath, "utf8"));
  assert(Array.isArray(allEntries), "NERDC course index must be an array.");
  let entries = allEntries;
  if (courseArg) {
    const courseId = courseArg.slice("--course-id=".length);
    entries = entries.filter((entry) => entry.id === courseId);
    assert(entries.length === 1, `No unique course found for id ${courseId}.`);
  }
  if (limitArg) {
    const limit = Number(limitArg.slice("--limit=".length));
    assert(Number.isInteger(limit) && limit > 0, "--limit must be a positive integer.");
    entries = entries.slice(0, limit);
  }
  const selectedCourseIds = new Set(entries.map((entry) => entry.id));
  const completedEntries = [];
  const incompleteEntries = [];
  for (const entry of entries) {
    const filePath = path.resolve(courseRoot, entry.file);
    const course = JSON.parse(await readFile(filePath, "utf8"));
    if (assessmentIsComplete(course)) {
      completedEntries.push(entry.id);
    } else {
      incompleteEntries.push(entry);
    }
  }
  entries = incompleteEntries;
  if (completedEntries.length) {
    console.log(`Skipping ${completedEntries.length} already-complete course(s): ${completedEntries.join(", ")}.`);
  }
  if (selectedCourseIds.size > 0 && entries.length === 0) {
    console.log("All selected courses already have complete assessments.");
    return;
  }
  assert(entries.length > 0, "No courses selected.");

  if (args.has("--dry-run")) {
    console.log(`Would generate ${entries.length} courses: ${entries.length * 3 * termQuestionCount} term-test questions and ${entries.length * finalQuestionCount} final-exam questions.`);
    return;
  }

  const model = await discoverModel();
  const globalQuestionSet = new Set();
  for (const entry of allEntries) {
    const filePath = path.resolve(courseRoot, entry.file);
    const course = JSON.parse(await readFile(filePath, "utf8"));
    allQuestions(course).forEach((question) => {
      if (typeof question.question === "string") globalQuestionSet.add(normalizeText(question.question));
    });
  }

  console.log(`Using ${model}; generating ${entries.length} courses with concurrency ${concurrency}.`);
  await runPool(entries, (entry) => generateForCourse(entry, model, globalQuestionSet));
  console.log("Assessment generation completed.");
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : error);
  process.exitCode = 1;
});
