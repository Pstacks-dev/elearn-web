const schoolPhotos = {
  landing: "/media/course-images/landing-students.jpg",
  auth: "/media/course-images/kwara-secondary-classroom-40.jpg",
} as const;

const courseArtwork = [
  { file: "subject-chemistry.svg", description: "laboratory glassware and a molecule model", match: /chemistry/i },
  { file: "subject-biology.svg", description: "a leaf, cell, and microscope", match: /biology|intermediate science/i },
  { file: "subject-physics.svg", description: "an atom, magnet, and light bulb", match: /physics/i },
  { file: "subject-mathematics.svg", description: "geometric shapes, a ruler, and equations", match: /mathematics/i },
  { file: "subject-language.svg", description: "open books and speech bubbles", match: /english|literature|arabic|french|hausa|igbo|yoruba/i },
  { file: "subject-agriculture.svg", description: "growing crops and a watering can", match: /agriculture|horticulture|livestock/i },
  { file: "subject-commerce.svg", description: "a ledger, calculator, and rising chart", match: /accounting|business studies|commerce|economics|marketing/i },
  { file: "subject-technology.svg", description: "a computer chip and connected circuits", match: /computer|digital technolog|solar pv|technical drawing/i },
  { file: "subject-geography.svg", description: "a globe, map pin, and landmark", match: /geography|government|history|citizenship|heritage/i },
  { file: "subject-christian-religious-studies.svg", description: "an open Bible and cross", match: /christian religious studies/i },
  { file: "subject-islamic-studies.svg", description: "an open Quran and crescent", match: /islamic studies/i },
  { file: "subject-arts.svg", description: "a paint palette, brush, and music notes", match: /arts|music|fashion|beauty and cosmetology/i },
  { file: "subject-foods.svg", description: "a cooking pot, spoon, and fresh ingredients", match: /foods and nutrition|catering craft|home management/i },
  { file: "subject-health.svg", description: "a first-aid kit and a running figure", match: /health education|physical education/i },
] as const;

function findArtwork(title: string, subject?: string) {
  const searchText = `${subject ?? ""} ${title}`;
  return courseArtwork.find((artwork) => artwork.match.test(searchText)) ?? {
    file: "subject-general.svg",
    description: "an open textbook and learning materials",
  };
}

export function getCourseImage(title: string, subject?: string) {
  return `/media/course-images/${findArtwork(title, subject).file}`;
}

export function getCourseImageAlt(title: string, subject?: string) {
  const name = subject || title || "School subject";
  return `${name} course illustration featuring ${findArtwork(title, subject).description}.`;
}

export function getSecondarySchoolImage(placement: keyof typeof schoolPhotos) {
  return schoolPhotos[placement];
}

export function getSecondarySchoolImageAlt(placement: keyof typeof schoolPhotos) {
  const description = placement === "landing"
    ? "Secondary school students learning together in a classroom."
    : "Nigerian secondary school students learning together.";
  return description;
}

export function getAdminImage() {
  return "/media/course-images/photo-1556761175-b413da4baf72.jpg";
}

export function getAdminImageAlt() {
  return "Professionals collaborating around a table at work.";
}

export function getCourseSubject(title: string, subject?: string) {
  return subject || title || "Secondary school";
}

export function getLessonImage(courseTitle: string, courseLevel: string, moduleTitle: string, lessonTitle: string) {
  const key = `${courseTitle}|${courseLevel}|${moduleTitle}|${lessonTitle}`.normalize("NFKC");
  let firstHash = 0x811c9dc5;
  let secondHash = 0x9e3779b9;

  for (let index = 0; index < key.length; index += 1) {
    const code = key.charCodeAt(index);
    firstHash = Math.imul(firstHash ^ code, 0x01000193);
    secondHash = Math.imul(secondHash ^ code, 0x85ebca6b);
  }

  const name = `${(firstHash >>> 0).toString(16).padStart(8, "0")}${(secondHash >>> 0).toString(16).padStart(8, "0")}`;
  return `/media/lesson-diagrams/${name}.svg`;
}
