import { getAllCourseCardSummaries } from "@/lib/course-index";
import NerdcCourseCatalog from "../nerdc-course-catalog";

export default async function CoursesPage() {
  const courses = await getAllCourseCardSummaries();
  return <NerdcCourseCatalog courses={courses} />;
}
