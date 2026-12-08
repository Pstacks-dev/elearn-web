import "server-only";

import { readFile } from "node:fs/promises";
import path from "node:path";
import { cleanCourseMaterial, isPrefaceOrOcrItem } from "./course-display";
import {
  getAllCourses,
  getCourseModulesWithLessonFallback,
  stripSourceUrls,
  type CourseData,
  type CourseModule,
  type LessonItem,
  type QuestionItem,
} from "./course-index";

export {
  getAllCourses,
  getCoursesByClass,
  getCoursesByGroup,
  stripSourceUrls,
} from "./course-index";
export type {
  CourseClass,
  CourseData,
  CourseModule,
  CourseSummary,
  LessonItem,
  NERDCGroup,
  QuestionItem,
  SubjectCode,
} from "./course-index";

type JsonRecord = Record<string, unknown>;

const excludedTitles = new Set([
  "quebec",
  "hampton roads",
  "african-american vernacular",
]);
const COURSE_CACHE_LIMIT = 4;
const courseCache = new Map<string, Promise<CourseData | null>>();

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function nonEmptyString(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function stringList(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : [];
}

function isExcludedTitle(value: unknown): boolean {
  return typeof value === "string" &&
    excludedTitles.has(value.trim().toLocaleLowerCase());
}

function normalizeQuestion(value: unknown): QuestionItem | string | null {
  if (typeof value === "string") return cleanCourseMaterial(value);
  if (!isRecord(value) || typeof value.question !== "string") return null;
  const questionText = cleanCourseMaterial(value.question).trim();
  if (!questionText) return null;
  if (!questionText) return null;
  const question: QuestionItem = { question: questionText };
  if (Array.isArray(value.options)) {
    question.options = value.options.filter(
      (option): option is string => typeof option === "string",
    ).map(cleanCourseMaterial).filter(Boolean);
  }
  if (typeof value.answer === "string") question.answer = cleanCourseMaterial(value.answer);
  if (typeof value.explanation === "string") {
    question.explanation = cleanCourseMaterial(value.explanation);
  }
  return question;
}

function normalizeQuestions(value: unknown): QuestionItem[] {
  return Array.isArray(value)
    ? value
      .map(normalizeQuestion)
      .filter((question): question is QuestionItem =>
        question !== null && typeof question !== "string",
      )
    : [];
}

function normalizeLesson(value: unknown): LessonItem | null {
  if (
    !isRecord(value) ||
    isExcludedTitle(value.title) ||
    isExcludedTitle(value.topic) ||
    isPrefaceOrOcrItem(value.title) ||
    isPrefaceOrOcrItem(value.topic)
  ) {
    return null;
  }
  const questions = Array.isArray(value.questions)
    ? value.questions
      .map(normalizeQuestion)
      .filter((question): question is string | QuestionItem => question !== null)
    : undefined;

  return {
    course_title: cleanCourseMaterial(nonEmptyString(value.course_title)),
    module_title: isPrefaceOrOcrItem(value.module_title)
      ? ""
      : cleanCourseMaterial(nonEmptyString(value.module_title)),
    topic: cleanCourseMaterial(nonEmptyString(value.topic)),
    title: cleanCourseMaterial(nonEmptyString(value.title)) || "Untitled lesson",
    lesson_notes: cleanCourseMaterial(nonEmptyString(value.lesson_notes)),
    content: cleanCourseMaterial(nonEmptyString(value.content)),
    ...(typeof value.licence === "string"
      ? { licence: cleanCourseMaterial(value.licence) }
      : {}),
    ...(questions ? { questions } : {}),
  };
}

function normalizeModule(value: unknown, fallbackNumber: number): CourseModule {
  const moduleData = isRecord(value) ? value : {};
  const term = moduleData.term === "First Term" ||
      moduleData.term === "Second Term" ||
      moduleData.term === "Third Term"
    ? moduleData.term
    : (["First Term", "Second Term", "Third Term"][fallbackNumber - 1] as CourseModule["term"]);
  const test = isRecord(moduleData.test) ? moduleData.test : {};
  const lessons = Array.isArray(moduleData.lessons)
    ? moduleData.lessons
      .map(normalizeLesson)
      .filter((lesson): lesson is LessonItem => lesson !== null)
    : [];

  return {
    number: typeof moduleData.number === "number" ? moduleData.number : fallbackNumber,
    term,
    title: isExcludedTitle(moduleData.title) ||
        isPrefaceOrOcrItem(moduleData.title)
      ? term
      : nonEmptyString(moduleData.title) || term,
    topics: stringList(moduleData.topics).filter((topic) =>
      !isExcludedTitle(topic) && !isPrefaceOrOcrItem(topic),
    ),
    lessons,
    test: { questions: normalizeQuestions(test.questions) },
  };
}

async function loadCourseById(id: string): Promise<CourseData | null> {
  const summary = (await getAllCourses()).find((course) => course.id === id);
  if (!summary) return null;

  const coursePath = path.join(
    process.cwd(),
    "output",
    "nerdc_2026",
    summary.file,
  );
  const parsed: unknown = JSON.parse(await readFile(coursePath, "utf8"));
  if (!isRecord(parsed) || parsed.id !== summary.id) {
    throw new Error(`Course file does not match curriculum entry: ${summary.id}`);
  }

  const rawModules = Array.isArray(parsed.modules)
    ? parsed.modules.filter(isRecord)
    : [];
  const modules = await getCourseModulesWithLessonFallback(summary, rawModules);
  const mergedCourse: JsonRecord = { ...parsed, modules };
  const course = stripSourceUrls(mergedCourse);
  const courseModules = Array.isArray(course.modules)
    ? course.modules.filter(isRecord)
    : [];
  return {
    code: nonEmptyString(course.code) || summary.code,
    id: summary.id,
    class: summary.class,
    subject: cleanCourseMaterial(nonEmptyString(course.subject) || summary.subject),
    subject_code: summary.subject_code,
    group: summary.group,
    course_title: cleanCourseMaterial(nonEmptyString(course.course_title) || summary.subject),
    status: nonEmptyString(course.status),
    modules: courseModules.map((moduleData, index) =>
      normalizeModule(moduleData, index + 1),
    ),
    final_exam: {
      questions: isRecord(course.final_exam)
        ? normalizeQuestions(course.final_exam.questions)
        : [],
    },
  };
}

export async function getCourseById(id: string): Promise<CourseData | null> {
  const cached = courseCache.get(id);
  if (cached) {
    courseCache.delete(id);
    courseCache.set(id, cached);
    return cached;
  }

  const pending = loadCourseById(id);
  courseCache.set(id, pending);
  if (courseCache.size > COURSE_CACHE_LIMIT) {
    const oldestId = courseCache.keys().next().value;
    if (oldestId) courseCache.delete(oldestId);
  }

  try {
    return await pending;
  } catch (error) {
    if (courseCache.get(id) === pending) courseCache.delete(id);
    throw error;
  }
}

export async function getLesson(
  id: string,
  moduleNumber: number,
  lessonIndex: number,
): Promise<LessonItem | null> {
  if (!Number.isInteger(moduleNumber) || !Number.isInteger(lessonIndex)) return null;
  const course = await getCourseById(id);
  const courseModule = course?.modules.find((item) => item.number === moduleNumber);
  return courseModule?.lessons[lessonIndex] ?? null;
}
