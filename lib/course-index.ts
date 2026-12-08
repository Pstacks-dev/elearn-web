import "server-only";

import { readFile } from "node:fs/promises";
import path from "node:path";
import { cleanThirdPartyReferences, isPrefaceOrOcrItem } from "./course-display";

export const NERDC_SUBJECT_CODES = [
  "ENG", "MTH", "ISC", "DGT", "PHE", "HIS", "SCS", "CHS", "CCA", "BUS",
  "CRS", "ISL", "HAU", "IGB", "YOR", "FRE", "ARB", "SPV", "FDG", "LVS",
  "BTY", "CHG", "HRT", "BIO", "CHM", "PHY", "AGR", "FMT", "PED", "HED",
  "FDN", "GEO", "TDR", "LIT", "GOV", "VAR", "MUS", "HMG", "CAT", "ACC",
  "COM", "MKT", "ECO",
] as const;

export const COURSE_CLASSES = [
  "JSS1", "JSS2", "JSS3", "SS1", "SS2", "SS3",
] as const;

export const NERDC_GROUPS = [
  "Core", "General", "Science", "Art", "Commercial", "Trades", "Languages",
  "Religion",
] as const;

export type SubjectCode = (typeof NERDC_SUBJECT_CODES)[number];
export type CourseClass = (typeof COURSE_CLASSES)[number];
export type NERDCGroup = (typeof NERDC_GROUPS)[number];

export interface CourseSummary {
  code: string;
  id: string;
  class: CourseClass;
  subject: string;
  subject_code: SubjectCode;
  group: NERDCGroup;
  file: string;
  topics: string[];
}

export interface CourseCardSummary extends CourseSummary {
  lessonCount: number;
  quizCount: number;
  examQuestionCount: number;
}

export interface QuestionItem {
  question: string;
  options?: string[];
  answer?: string;
  explanation?: string;
}

export interface LessonItem {
  course_title: string;
  module_title: string;
  topic: string;
  title: string;
  lesson_notes: string;
  content: string;
  licence?: string;
  questions?: (string | QuestionItem)[];
}

export interface CourseModule {
  number: number;
  term: "First Term" | "Second Term" | "Third Term";
  title: string;
  topics: string[];
  lessons: LessonItem[];
  test: { questions: QuestionItem[] };
}

export interface CourseData {
  code: string;
  id: string;
  class: CourseClass;
  subject: string;
  subject_code: SubjectCode;
  group: NERDCGroup;
  course_title: string;
  status: string;
  modules: CourseModule[];
  final_exam: { questions: QuestionItem[] };
}

function assessmentSample(
  questionGroups: (string | QuestionItem)[][],
  limit: number,
): QuestionItem[] {
  const seen = new Set<string>();
  const questions: QuestionItem[] = [];

  for (const group of questionGroups) {
    for (const value of group) {
      const question = typeof value === "string" ? { question: value } : value;
      const text = question.question.trim();
      const key = text.toLocaleLowerCase().replace(/\s+/g, " ");
      if (!text || seen.has(key)) continue;
      seen.add(key);
      questions.push({ ...question, question: text });
    }
  }

  if (questions.length <= limit) return questions;
  return Array.from({ length: limit }, (_, index) =>
    questions[Math.floor((index * questions.length) / limit)],
  );
}

export function getModuleAssessmentQuestions(module: CourseModule): QuestionItem[] {
  if (module.test.questions.length) return module.test.questions;
  return assessmentSample(
    module.lessons.map((lesson) => lesson.questions ?? []),
    25,
  );
}

export function getFinalExamQuestions(course: CourseData): QuestionItem[] {
  if (course.final_exam.questions.length) return course.final_exam.questions;
  return assessmentSample(
    course.modules.flatMap((module) =>
      module.lessons.map((lesson) => lesson.questions ?? []),
    ),
    40,
  );
}

type JsonRecord = Record<string, unknown>;

const excludedTitles = new Set([
  "quebec",
  "hampton roads",
  "african-american vernacular",
]);

let catalogPromise: Promise<CourseSummary[]> | undefined;
let courseCardSummariesPromise: Promise<CourseCardSummary[]> | undefined;

function isRecord(value: unknown): value is JsonRecord {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isCourseClass(value: unknown): value is CourseClass {
  return typeof value === "string" &&
    (COURSE_CLASSES as readonly string[]).includes(value);
}

function isSubjectCode(value: unknown): value is SubjectCode {
  return typeof value === "string" &&
    (NERDC_SUBJECT_CODES as readonly string[]).includes(value);
}

function isNERDCGroup(value: unknown): value is NERDCGroup {
  return typeof value === "string" &&
    (NERDC_GROUPS as readonly string[]).includes(value);
}

function stringList(value: unknown): string[] {
  return Array.isArray(value)
    ? value.filter((item): item is string => typeof item === "string")
    : [];
}

function isNonNegativeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isInteger(value) && value >= 0;
}

function isExcludedTitle(value: unknown): boolean {
  return typeof value === "string" &&
    (excludedTitles.has(value.trim().toLocaleLowerCase()) ||
      isPrefaceOrOcrItem(value));
}

export function stripSourceUrls<T>(value: T): T {
  if (typeof value === "string") {
    return cleanThirdPartyReferences(value) as T;
  }
  if (Array.isArray(value)) {
    return value.map((item) => stripSourceUrls(item)) as T;
  }
  if (!isRecord(value)) return value;

  const clean: JsonRecord = {};
  for (const [key, nested] of Object.entries(value)) {
    if (key.toLocaleLowerCase() !== "source_url") {
      clean[key] = stripSourceUrls(nested);
    }
  }
  return clean as T;
}

export async function getCourseModulesWithLessonFallback(
  summary: CourseSummary,
  modules: JsonRecord[],
): Promise<JsonRecord[]> {
  if (!modules.some((module) =>
    !Array.isArray(module.lessons) || module.lessons.length === 0
  )) {
    return modules;
  }

  const sourcePath = path.join(process.cwd(), "courses", summary.file);
  const sourceParsed: unknown = JSON.parse(await readFile(sourcePath, "utf8"));
  if (
    !isRecord(sourceParsed) ||
    sourceParsed.id !== summary.id ||
    !Array.isArray(sourceParsed.modules)
  ) {
    throw new Error(`Source course file does not match curriculum entry: ${summary.id}`);
  }

  const sourceModules = sourceParsed.modules.filter(isRecord);
  return modules.map((module, index) => {
    if (Array.isArray(module.lessons) && module.lessons.length > 0) return module;
    const sourceLessons = sourceModules[index]?.lessons;
    return Array.isArray(sourceLessons) && sourceLessons.length > 0
      ? { ...module, lessons: sourceLessons }
      : module;
  });
}

async function loadCatalog(): Promise<CourseSummary[]> {
  catalogPromise ??= readFile(
    path.join(process.cwd(), "output", "nerdc_2026", "curriculum.json"),
    "utf8",
  ).then((text) => {
    const parsed: unknown = JSON.parse(text);
    if (!Array.isArray(parsed)) {
      throw new Error("The NERDC curriculum index must be an array.");
    }

    const ids = new Set<string>();
    const courses: CourseSummary[] = [];
    for (const entry of parsed) {
      if (
        !isRecord(entry) ||
        typeof entry.id !== "string" ||
        typeof entry.code !== "string" ||
        !isCourseClass(entry.class) ||
        typeof entry.subject !== "string" ||
        !isSubjectCode(entry.subject_code) ||
        !isNERDCGroup(entry.group) ||
        typeof entry.file !== "string" ||
        !entry.file.startsWith(`${entry.class.toLocaleLowerCase()}/`) ||
        entry.file.includes("..") ||
        ids.has(entry.id)
      ) {
        continue;
      }
      ids.add(entry.id);
      courses.push({
        code: entry.code,
        id: entry.id,
        class: entry.class,
        subject: entry.subject,
        subject_code: entry.subject_code,
        group: entry.group,
        file: entry.file,
        topics: stringList(entry.topics).filter((topic) => !isExcludedTitle(topic)),
      });
    }
    return courses;
  });
  return catalogPromise;
}

export async function getAllCourses(): Promise<CourseSummary[]> {
  return loadCatalog();
}

export function getAllCourseCardSummaries(): Promise<CourseCardSummary[]> {
  courseCardSummariesPromise ??= loadCourseCardSummaries().catch((error: unknown) => {
    courseCardSummariesPromise = undefined;
    throw error;
  });
  return courseCardSummariesPromise;
}

async function loadCourseCardSummaries(): Promise<CourseCardSummary[]> {
  const courses = await loadCatalog();
  const summaryPath = path.join(
    process.cwd(),
    "output",
    "nerdc_2026",
    "course-card-summaries.json",
  );
  const parsed: unknown = JSON.parse(await readFile(summaryPath, "utf8"));
  if (!Array.isArray(parsed) || parsed.length !== courses.length) {
    throw new Error(
      "Course card summaries are missing or out of date. Run npm run course-summaries:generate.",
    );
  }

  return parsed.map((entry, index) => {
    const course = courses[index];
    if (
      !isRecord(entry) ||
      entry.id !== course.id ||
      entry.code !== course.code ||
      entry.class !== course.class ||
      entry.subject !== course.subject ||
      entry.subject_code !== course.subject_code ||
      entry.group !== course.group ||
      entry.file !== course.file ||
      !Array.isArray(entry.topics) ||
      !entry.topics.every((topic) => typeof topic === "string") ||
      !isNonNegativeInteger(entry.lessonCount) ||
      !isNonNegativeInteger(entry.quizCount) ||
      !isNonNegativeInteger(entry.examQuestionCount)
    ) {
      throw new Error(`Course card summary does not match curriculum entry: ${course.id}`);
    }

    return {
      ...course,
      topics: entry.topics.filter((topic): topic is string =>
        typeof topic === "string" && !isExcludedTitle(topic),
      ),
      lessonCount: entry.lessonCount,
      quizCount: entry.quizCount,
      examQuestionCount: entry.examQuestionCount,
    };
  });
}

export async function getCoursesByClass(cls: CourseClass): Promise<CourseSummary[]> {
  if (!isCourseClass(cls)) return [];
  return (await loadCatalog()).filter((course) => course.class === cls);
}

export async function getCoursesByGroup(group: NERDCGroup): Promise<CourseSummary[]> {
  if (!isNERDCGroup(group)) return [];
  return (await loadCatalog()).filter((course) => course.group === group);
}
