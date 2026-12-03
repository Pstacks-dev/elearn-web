const courseImageRules: Array<[RegExp, string, string]> = [
  [/further mathematics/i, "Further Mathematics", "photo-1509228468518-180dd4864904"],
  [/mathematics/i, "Mathematics", "photo-1509228468518-180dd4864904"],
  [/literature in english/i, "Literature in English", "photo-1506880018603-83d5b814b5a6"],
  [/english/i, "English Language", "photo-1506880018603-83d5b814b5a6"],
  [/agricultural science/i, "Agricultural Science", "photo-1500382017468-9049fed747ef"],
  [/computer studies|computer science/i, "Computer Studies", "photo-1498050108023-c5249f4df085"],
  [/data processing/i, "Data Processing", "photo-1498050108023-c5249f4df085"],
  [/history/i, "History", "photo-1461360228754-6e81c478b882"],
  [/christian religious studies|\bcrs\b/i, "Christian Religious Studies", "photo-1506880018603-83d5b814b5a6"],
  [/islamic studies|\birs\b/i, "Islamic Studies", "photo-1506880018603-83d5b814b5a6"],
  [/animal husbandry/i, "Animal Husbandry", "photo-1500382017468-9049fed747ef"],
  [/business studies/i, "Business Studies", "photo-1556761175-b413da4baf72"],
  [/commerce/i, "Commerce", "photo-1556761175-b413da4baf72"],
  [/financial accounting/i, "Financial Accounting", "photo-1556761175-b413da4baf72"],
  [/basic technology/i, "Basic Technology", "photo-1581091226825-a6a2a5aee158"],
  [/basic science/i, "Basic Science", "photo-1576086213369-97a306d36557"],
  [/biology/i, "Biology", "photo-1576086213369-97a306d36557"],
  [/chemistry/i, "Chemistry", "photo-1532094349884-543bc11b234d"],
  [/physics/i, "Physics", "photo-1635070041078-e363dbe005cb"],
  [/social studies/i, "Social Studies", "photo-1529107386315-e1a2ed48a620"],
  [/civic education/i, "Civic Education", "photo-1529107386315-e1a2ed48a620"],
  [/government/i, "Government", "photo-1529107386315-e1a2ed48a620"],
  [/geography/i, "Geography", "photo-1501785888041-af3ef285b470"],
  [/economics/i, "Economics", "photo-1556761175-b413da4baf72"],
  [/physical and health education|health and physical education|physical education/i, "Health and Physical Education", "photo-1517836357463-d25dfeac3438"],
];

const subjectImages: Record<string, string> = {
  "Basic Science": "photo-1532094349884-543bc11b234d",
  "Biology": "photo-1576086213369-97a306d36557",
  "Chemistry": "photo-1532094349884-543bc11b234d",
  "Physics": "photo-1635070041078-e363dbe005cb",
  "Mathematics": "photo-1509228468518-180dd4864904",
  "Further Mathematics": "photo-1509228468518-180dd4864904",
  "English Language": "photo-1506880018603-83d5b814b5a6",
  "Literature in English": "photo-1506880018603-83d5b814b5a6",
  "Agricultural Science": "photo-1500382017468-9049fed747ef",
  "Computer Studies": "photo-1498050108023-c5249f4df085",
  "Data Processing": "photo-1498050108023-c5249f4df085",
  "History": "photo-1461360228754-6e81c478b882",
  "Christian Religious Studies": "photo-1506880018603-83d5b814b5a6",
  "Islamic Studies": "photo-1506880018603-83d5b814b5a6",
  "Animal Husbandry": "photo-1500382017468-9049fed747ef",
  "Commerce": "photo-1556761175-b413da4baf72",
  "Business Studies": "photo-1556761175-b413da4baf72",
  "Financial Accounting": "photo-1556761175-b413da4baf72",
  "Basic Technology": "photo-1581091226825-a6a2a5aee158",
  "Social Studies": "photo-1529107386315-e1a2ed48a620",
  "Civic Education": "photo-1529107386315-e1a2ed48a620",
  "Government": "photo-1529107386315-e1a2ed48a620",
  "Economics": "photo-1556761175-b413da4baf72",
  "Geography": "photo-1501785888041-af3ef285b470",
  "Health and Physical Education": "photo-1517836357463-d25dfeac3438",
  English: "photo-1506880018603-83d5b814b5a6",
  Technology: "photo-1518770660439-4636190af475",
  Business: "photo-1556761175-b413da4baf72",
  Art: "photo-1561214115-f2f134cc4912",
  Languages: "photo-1546410531-bb4caa6b424d",
  Health: "photo-1576091160399-112ba8d25d1d",
  Music: "photo-1524368535928-5b5e00ddc76b",
};

function imageUrl(photoId: string) {
  return `/media/course-images/${photoId}.jpg`;
}

export function getCourseImage(title: string, subject?: string, savedUrl?: string | null) {
  // Course records may already have their own curated thumbnail. Always prefer it:
  // the previous order replaced saved course images with one generic image per subject,
  // which made every Business or Agriculture card look identical.
  if (savedUrl?.startsWith("/media/course-images/")) return savedUrl;

  const courseImage = courseImageRules.find(([pattern]) => pattern.test(title))?.[2];
  if (courseImage) return imageUrl(courseImage);

  const subjectImage = subjectImages[subject || ""];
  if (subjectImage) return imageUrl(subjectImage);

  if (savedUrl?.startsWith("/")) return savedUrl;
  return imageUrl("photo-1503676260728-1c00da094a0b");
}

export function getCourseSubject(title: string, subject?: string) {
  return courseImageRules.find(([pattern]) => pattern.test(title))?.[1] || subject || "General";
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
