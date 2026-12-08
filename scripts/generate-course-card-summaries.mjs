import { readFile, rename, writeFile } from "node:fs/promises";
import path from "node:path";
import process from "node:process";

const root = process.cwd();
const outputRoot = path.join(root, "output", "nerdc_2026");
const curriculumPath = path.join(outputRoot, "curriculum.json");
const summaryPath = path.join(outputRoot, "course-card-summaries.json");
const temporaryPath = `${summaryPath}.tmp`;
const excludedTitles = new Set([
  "quebec",
  "hampton roads",
  "african-american vernacular",
]);
const prefaceOrOcrPattern = /\b(?:preface|ocr)\b/i;
const courseClasses = new Set(["JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3"]);

function isRecord(value) {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function stringList(value) {
  return Array.isArray(value)
    ? value.filter((item) => typeof item === "string")
    : [];
}

function isPrefaceOrOcrItem(value) {
  return typeof value === "string" && prefaceOrOcrPattern.test(value);
}

function isExcludedTitle(value) {
  return typeof value === "string" &&
    (excludedTitles.has(value.trim().toLocaleLowerCase()) ||
      isPrefaceOrOcrItem(value));
}

function questionCount(value) {
  if (!Array.isArray(value)) return 0;
  return value.filter((question) =>
    typeof question === "string"
      ? question.trim().length > 0
      : isRecord(question) &&
        typeof question.question === "string" &&
        question.question.trim().length > 0,
  ).length;
}

function isExcludedLesson(value, courseId) {
  if (!isRecord(value)) return false;
  const title = typeof value.title === "string" ? value.title.trim() : "";
  const topic = typeof value.topic === "string" ? value.topic.trim() : "";
  return isPrefaceOrOcrItem(title) ||
    isPrefaceOrOcrItem(topic) ||
    (courseId === "ss1-further-mathematics" && /^(?:C[1-4])$/i.test(title));
}

async function loadModulesWithFallback(course, modules) {
  if (!modules.some((module) =>
    !Array.isArray(module.lessons) || module.lessons.length === 0
  )) {
    return modules;
  }

  const sourcePath = path.join(root, "courses", course.file);
  const source = JSON.parse(await readFile(sourcePath, "utf8"));
  if (!isRecord(source) || source.id !== course.id || !Array.isArray(source.modules)) {
    throw new Error(`Source course file does not match curriculum entry: ${course.id}`);
  }

  const sourceModules = source.modules.filter(isRecord);
  return modules.map((module, index) => {
    if (Array.isArray(module.lessons) && module.lessons.length > 0) return module;
    const sourceLessons = sourceModules[index]?.lessons;
    return Array.isArray(sourceLessons) && sourceLessons.length > 0
      ? { ...module, lessons: sourceLessons }
      : module;
  });
}

async function loadCardSummary(course) {
  if (
    !isRecord(course) ||
    typeof course.id !== "string" ||
    typeof course.class !== "string" ||
    !courseClasses.has(course.class) ||
    typeof course.file !== "string" ||
    !course.file.startsWith(`${course.class.toLocaleLowerCase()}/`) ||
    course.file.includes("..")
  ) {
    throw new Error("Curriculum contains an invalid course entry.");
  }

  const coursePath = path.join(outputRoot, course.file);
  const parsed = JSON.parse(await readFile(coursePath, "utf8"));
  if (!isRecord(parsed) || parsed.id !== course.id) {
    throw new Error(`Course file does not match curriculum entry: ${course.id}`);
  }

  const rawModules = Array.isArray(parsed.modules)
    ? parsed.modules.filter(isRecord)
    : [];
  const modules = await loadModulesWithFallback(course, rawModules);
  const lessonCount = modules.reduce((total, module) => {
    if (!Array.isArray(module.lessons)) return total;
    return total + module.lessons.filter((lesson) =>
      !isExcludedLesson(lesson, course.id),
    ).length;
  }, 0);
  const quizCount = modules.filter((module) =>
    (isRecord(module.test) && questionCount(module.test.questions) > 0) ||
    (Array.isArray(module.lessons) && module.lessons.some((lesson) =>
      isRecord(lesson) &&
      !isExcludedLesson(lesson, course.id) &&
      questionCount(lesson.questions) > 0,
    )),
  ).length;
  const lessonQuestionCount = modules.reduce((total, module) => {
    if (!Array.isArray(module.lessons)) return total;
    return total + module.lessons.reduce((moduleTotal, lesson) =>
      moduleTotal + (
        isRecord(lesson) && !isExcludedLesson(lesson, course.id)
          ? questionCount(lesson.questions)
          : 0
      ),
    0);
  }, 0);
  const finalExam = isRecord(parsed.final_exam) ? parsed.final_exam : {};

  return {
    code: course.code,
    id: course.id,
    class: course.class,
    subject: course.subject,
    subject_code: course.subject_code,
    group: course.group,
    file: course.file,
    topics: [...new Set(modules.flatMap((module) =>
      stringList(module.topics).filter((topic) => !isExcludedTitle(topic)),
    ))],
    lessonCount,
    quizCount,
    examQuestionCount: Array.isArray(finalExam.questions)
      ? questionCount(finalExam.questions) || Math.min(lessonQuestionCount, 40)
      : Math.min(lessonQuestionCount, 40),
  };
}

const curriculum = JSON.parse(await readFile(curriculumPath, "utf8"));
if (!Array.isArray(curriculum)) {
  throw new Error("The NERDC curriculum index must be an array.");
}

const summaries = new Array(curriculum.length);
let nextIndex = 0;
const workerCount = Math.min(6, curriculum.length);
await Promise.all(Array.from({ length: workerCount }, async () => {
  while (true) {
    const index = nextIndex++;
    if (index >= curriculum.length) return;
    summaries[index] = await loadCardSummary(curriculum[index]);
  }
}));

await writeFile(temporaryPath, `${JSON.stringify(summaries)}\n`, "utf8");
await rename(temporaryPath, summaryPath);
console.log(`Generated ${summaries.length} course card summaries.`);
