import fs from "node:fs/promises";
import path from "node:path";

const curriculumPath = path.resolve(process.cwd(), "data", "curriculum.json");
const applyChanges = process.argv.includes("--apply");
const curriculum = JSON.parse(await fs.readFile(curriculumPath, "utf8"));

const lessons = {
  "Living and Non-Living Things": {
    content: `# Living and Non-Living Things

## Meaning and characteristics

Living things are organisms that carry out life processes. They are made of cells and, in suitable conditions, obtain food or make it, respire, grow, respond to changes, remove waste and reproduce. Animals usually move from place to place, while plants are generally fixed in one place; movement alone is therefore not a reliable test of life. A seed may appear inactive, but it can germinate when it receives water, air and suitable warmth. A stone does not grow by taking in food or produce offspring.

Non-living things do not carry out the complete set of life processes. A wooden desk came from a tree and is once-living material, but it no longer grows or reproduces. A motor car moves and uses fuel, yet it is not an organism: its movement is produced by a machine, not by coordinated cells and life processes. These comparisons show why one feature must not be used by itself to classify an object.

## Observation in the local environment

Observe a potted plant, a small insect and a plastic bottle in the school compound without harming them. Record visible features such as growth, response to touch, or the presence of roots and leaves. Do not touch unknown animals or taste any specimen. Compare the evidence with the life processes, then state whether each item is living, non-living or once living. A conclusion should be supported by more than appearance.

In a school garden, a seedling that bends toward light is responding to its surroundings; it is not choosing to move as a person does. Learners can compare the seedling with a dry leaf and a plastic leaf. A dry leaf is no longer a living organ, although it came from a plant. Classification based on evidence helps us understand organisms and care responsibly for living things.`,
    objective:
      "By the end of the lesson, learners should distinguish living, non-living and once-living things using observable life processes.",
    behavioralObjectives: [
      "List at least four life processes of living organisms.",
      "Classify familiar specimens as living, non-living or once living and justify each choice with evidence.",
      "Explain why movement alone does not prove that an object is living.",
    ],
    activity:
      "In pairs, observe a plant, an insect from a safe distance, a stone and a wooden object. Record two observations for each and explain the classification without harming the specimens.",
  },
  "The Cell": {
    content: `# The Cell

## The basic unit of life

A cell is the smallest structural and functional unit of a living organism. Some organisms, such as many bacteria, consist of one cell; humans, maize plants and goats consist of many cells working together. Cells are usually too small to see clearly with the unaided eye, so a microscope is used to magnify them. Magnification makes an image appear larger; it does not create extra detail or change the actual size of the cell.

Many cells have a cell membrane that controls what enters and leaves, cytoplasm where many cell activities occur, and a nucleus that contains genetic material and helps direct activities. A typical plant cell also has a rigid cell wall outside its membrane and may contain chloroplasts, where green plants capture light for photosynthesis. A large vacuole can store cell sap. Animal cells do not have a cell wall or chloroplasts. These are useful differences, but cells vary according to their functions.

## From cells to organisms

In a human body, similar cells form tissues, tissues form organs and organs work together in systems. A group of muscle cells, for example, contributes to movement. In a maize plant, cells in the leaf help make food, while cells in the root absorb water and minerals. Specialisation allows an organism to perform several tasks efficiently.

When viewing a prepared slide, begin with low magnification, focus carefully and draw only structures that can actually be seen. Use a sharp pencil, a clear title and labels that touch the structure being named. Do not invent a nucleus or chloroplast in a drawing if the microscope image does not show it. A labelled onion-skin slide may show cell walls clearly, while a cheek-cell slide shows a different outline. The cell concept connects visible structures to the organised processes that make life possible.`,
    objective:
      "By the end of the lesson, learners should describe the cell as the basic unit of life and compare typical plant and animal cells.",
    behavioralObjectives: [
      "Define a cell and explain why it is called the basic unit of life.",
      "Identify the cell membrane, cytoplasm and nucleus on a suitable diagram.",
      "State two differences between a typical plant cell and an animal cell.",
    ],
    activity:
      "Study a prepared onion-skin or cheek-cell diagram. Draw a simple labelled cell and list which features are visible, avoiding labels that cannot be supported by the image.",
  },
  "Classification of Living Things": {
    content: `# Classification of Living Things

## Why organisms are classified

Classification is the orderly grouping of organisms according to shared observable features. Scientists use classification to identify organisms, compare them and communicate about them accurately. A name such as “small green thing” is not precise; features such as leaves, body covering, number of legs and way of feeding provide better evidence. Organisms should be compared using the same characteristics rather than a single impression.

Plants can be grouped by features such as whether they produce flowers and seeds. Animals can be divided into vertebrates, which have a backbone, and invertebrates, which do not. Vertebrate groups include fish, amphibians, reptiles, birds and mammals. A goat is a mammal because it has hair and feeds its young with milk; a tilapia is a fish with fins and gills. An insect such as a grasshopper is an invertebrate with six legs and a body divided into sections.

## Use a simple identification key

A branching key asks a series of questions with two contrasting choices. For example: “Does the animal have a backbone?” If yes, follow the vertebrate branch; if no, follow the invertebrate branch. Further questions can separate a bird from a mammal by checking for feathers or hair. Each choice must be based on an observable feature. A key is only useful when its descriptions are clear and its branches lead to an identification.

On a school walk, learners may observe a butterfly, earthworm, lizard and pigeon without collecting or injuring them. Record visible features and use a simple key to group them. Do not classify an animal as a bird merely because it flies: bats fly but are mammals, and some birds cannot fly. Classification is a method for organising evidence, not a way of ranking organisms as better or worse. Respect living things and avoid handling unfamiliar plants or animals.`,
    objective:
      "By the end of the lesson, learners should classify familiar organisms using observable characteristics and a simple branching key.",
    behavioralObjectives: [
      "Explain the purpose of classifying living things.",
      "Distinguish vertebrates from invertebrates using the presence or absence of a backbone.",
      "Use a two-choice key to group at least four familiar organisms.",
    ],
    activity:
      "Use pictures of a butterfly, earthworm, lizard and pigeon to construct a two-choice key. Test the key with a partner and revise any question that is unclear.",
  },
  "Parts of a Flowering Plant": {
    content: `# Parts of a Flowering Plant

## Plant organs and their functions

A flowering plant has organs that work together. Roots anchor the plant and absorb water and dissolved mineral salts from the soil. Some roots, such as cassava roots, also store food. The stem supports leaves and flowers and transports water and minerals upward; it also carries food made in the leaves to other parts. A stem may be soft and green, as in many young plants, or woody, as in a mature tree.

Leaves are the main sites of photosynthesis in most green plants. Their broad surfaces capture light, and tiny openings called stomata allow gases to move in and out. The flower is the reproductive organ of a flowering plant. After pollination and fertilisation, the ovary may develop into a fruit containing seeds. A fruit protects the seeds and may help disperse them. Not every flower becomes a fruit, because successful reproduction depends on several conditions.

## Observe without damaging the plant

Examine a whole weed or a potted plant with the teacher's permission. Identify roots, stem, leaves and, if present, flowers or fruits. Make a labelled drawing that shows how each part is attached; do not pull up a growing plant just to see its roots. A maize plant has fibrous roots and a jointed stem, while a young bean plant has a different root arrangement and broad leaves. These differences help identify plants, but the basic organs have related jobs.

The parts depend on one another. If roots cannot obtain water, leaves may wilt; if leaves are removed, the plant has less surface for making food. A cut stem can interrupt transport. Farmers protect roots and stems when weeding and avoid unnecessary damage to young crops. Correctly naming a plant part is only the first step; learners should connect its structure with its function and use observations to support their explanations.`,
    objective:
      "By the end of the lesson, learners should identify the main organs of a flowering plant and relate each structure to its function.",
    behavioralObjectives: [
      "Label the root, stem, leaves and flower on a flowering-plant diagram.",
      "State the main function of each labelled plant organ.",
      "Compare one visible feature of a maize plant with a bean plant.",
    ],
    activity:
      "Observe a potted flowering plant or a teacher-provided diagram. Draw and label its organs, then explain how water travels from the soil to the leaves.",
  },
  "Food and Nutrition": {
    content: `# Food and Nutrition

## Nutrients and their functions

Food supplies nutrients needed for energy, growth, repair and healthy body functions. Carbohydrates provide much of the body's energy; common Nigerian sources include yam, maize, rice, cassava and plantain. Proteins support growth and repair of body tissues. Beans, eggs, fish, meat and groundnuts are examples. Fats and oils provide concentrated energy and help the body use some vitamins, but large amounts of fried or oily food should not replace a varied diet.

Vitamins and minerals are needed in smaller quantities for normal body processes. Fruits and vegetables such as oranges, pawpaw, tomatoes, ugu and okra provide different vitamins and minerals. Water is essential for processes including digestion and temperature control. Fibre from fruits, vegetables and whole grains helps food move through the digestive tract. No single food contains every nutrient in the right amount, so a balanced diet includes a suitable variety and quantity.

## Plan a balanced meal

A meal does not have to be expensive to be nutritious. A plate of beans with a modest portion of rice and vegetables can provide protein, carbohydrate and micronutrients. A portion of fish with yam and leafy vegetables is another example. The exact needs of a person depend on age, activity and health. Food choices may also be shaped by availability, culture, cost and medical advice; avoid shaming people for what they can afford.

Food safety is part of nutrition. Wash hands before preparing or eating food, use clean water, cover cooked food and separate raw food from ready-to-eat meals. Spoiled food may contain harmful organisms even when it looks acceptable. For classwork, identify the main nutrients in a familiar meal and explain the role of each ingredient. Do not claim that one food cures illness or that a meal is balanced merely because it fills the plate. A varied, safe diet supports growth and everyday activity.`,
    objective:
      "By the end of the lesson, learners should identify major nutrients, state their functions and assess the variety in a familiar meal.",
    behavioralObjectives: [
      "Name the main nutrient groups and give one local food source for each.",
      "Match carbohydrates, proteins and water with their major functions.",
      "Explain two safe food-handling practices.",
    ],
    activity:
      "In groups, list the foods in a familiar meal and sort them by their main nutrient contribution. Suggest one affordable local fruit or vegetable that could add variety.",
  },
  "The Digestive System": {
    content: `# The Digestive System

## From food to absorbable nutrients

Digestion is the breakdown of large, complex food substances into smaller soluble substances that the body can absorb. It involves mechanical digestion, such as chewing, and chemical digestion by enzymes. Food passes through the alimentary canal: mouth, oesophagus, stomach, small intestine, large intestine, rectum and anus. Several organs assist digestion even though food does not pass through them.

In the mouth, teeth cut and grind food, while saliva moistens it and begins the digestion of starch. The tongue helps form a bolus for swallowing. Muscular movement called peristalsis pushes food down the oesophagus. The stomach churns food and mixes it with digestive juices. In the small intestine, digestion is completed and most digested nutrients pass through the intestinal wall into the blood. The liver produces bile, which helps break fat into small droplets; the pancreas releases digestive juices into the small intestine. Water is absorbed mainly in the large intestine, and undigested waste leaves the body through the anus.

## Care for the digestive system

Chew food well and eat a varied diet containing fibre, such as vegetables, beans and fruits. Drink safe water and wash hands before eating. Contaminated food and water can cause diarrhoeal illness; food should be covered and stored safely. Do not share unverified claims about treating stomach pain: persistent or severe symptoms need an adult's help and qualified health advice.

Trace a piece of cooked yam from the mouth through the digestive tract. Explain where mechanical breakdown occurs, where nutrients are absorbed and why the large intestine is not the main site for absorbing digested food. The digestive system does not simply “turn food into energy”; it makes nutrients available for cells, where other processes release usable energy.`,
    objective:
      "By the end of the lesson, learners should trace the route of food and explain where digestion and nutrient absorption occur.",
    behavioralObjectives: [
      "Arrange the main organs of the alimentary canal in the correct order.",
      "Distinguish mechanical digestion from chemical digestion.",
      "Describe the main roles of the small intestine and large intestine.",
    ],
    activity:
      "Use arrows on a digestive-system diagram to trace a swallowed piece of food. Add a note beside each organ describing its role in the process.",
  },
  "Breathing and Respiration": {
    content: `# Breathing and Respiration

## Two related but different processes

Breathing is the physical movement of air into and out of the lungs. Respiration is a chemical process in cells that releases energy from food. They are connected because breathing brings oxygen into the body and removes some carbon dioxide, while the blood transports gases between the lungs and body tissues. Breathing itself does not release energy from food.

During inhalation, the ribs move upward and outward and the diaphragm contracts and moves downward. The chest cavity becomes larger, so air enters the lungs. During exhalation, the diaphragm relaxes and moves upward, the chest cavity becomes smaller and air is pushed out. In the lungs, oxygen passes into the blood and carbon dioxide passes from the blood into the air spaces to be breathed out.

In aerobic respiration, glucose reacts with oxygen to release energy, producing carbon dioxide and water. A simple word equation is: glucose + oxygen → carbon dioxide + water + energy. Cells use the released energy for activities such as growth, movement and repair. During vigorous activity, muscles need energy more quickly, so breathing and pulse rates usually increase. This is why a learner may breathe faster after running, then gradually return to a resting rate.

Compare breathing before and after a short, safe period of stepping in place, with teacher guidance. Count breaths for the same length of time and record the results. Do not hold your breath or compete to see who can breathe least. Asthma and other breathing conditions require individual care; a learner should follow their health plan and tell the teacher if they feel unwell. The comparison illustrates a response to activity, not a diagnosis of health.`,
    objective:
      "By the end of the lesson, learners should distinguish breathing from respiration and describe the movement of air during inhalation and exhalation.",
    behavioralObjectives: [
      "Define breathing and cellular respiration in their correct meanings.",
      "Describe the role of the diaphragm during inhalation and exhalation.",
      "Write the word equation for aerobic respiration.",
    ],
    activity:
      "With teacher guidance, count breaths at rest and after gentle stepping in place. Record both counts and explain why they may differ, without treating the result as a medical test.",
  },
  "Ecosystems and Food Chains": {
    content: `# Ecosystems and Food Chains

## Living things interact with their surroundings

An ecosystem includes living organisms and the non-living parts of their environment, together with the relationships among them. Plants, animals, fungi and microorganisms are biotic components. Air, water, soil, light and temperature are abiotic components. A school garden, pond or patch of grass can be studied as a small ecosystem, although its boundaries are chosen for the investigation.

Green plants are producers because they make food by photosynthesis using light, water and carbon dioxide. Animals are consumers because they obtain food by eating plants or other animals. Decomposers, including many fungi and bacteria, break down dead material and return nutrients to the environment. A food chain shows one pathway of feeding. For example: grass → grasshopper → lizard → hawk. The arrow points from the organism being eaten to the organism that eats it, showing the direction in which food energy is transferred.

Food chains are linked into food webs because most organisms have more than one food source or predator. If grasshoppers become scarce, lizards may have less food; the change can affect other organisms too. This does not mean that every change causes the same effect in every ecosystem. Rainfall, habitat, disease and human activities may also influence populations.

Observe a garden or use a picture rather than catching animals. Identify one producer, possible consumers and decomposers, then draw a food chain with arrows in the correct direction. Do not describe the sun as a producer: it is the original energy source, while green plants are the producers. Avoid saying that predators are “bad”; each organism has a role, and balance depends on many interacting relationships. Protecting soil, water and vegetation helps maintain habitats.`,
    objective:
      "By the end of the lesson, learners should identify biotic and abiotic components and construct a correctly directed food chain.",
    behavioralObjectives: [
      "Distinguish biotic from abiotic ecosystem components.",
      "Classify an organism as a producer, consumer or decomposer using its feeding role.",
      "Draw a food chain with arrows showing the direction of food-energy transfer.",
    ],
    activity:
      "Use observations from a school garden or a teacher-provided ecosystem picture to identify two abiotic components and construct one food chain.",
  },
  "Environmental Pollution and Conservation": {
    content: `# Environmental Pollution and Conservation

## Pollution, causes and effects

Environmental pollution occurs when harmful substances or forms of energy enter the environment and cause damage or unacceptable change. Air pollution can come from vehicle exhaust, smoke from burning waste or industrial emissions. Water pollution may result from sewage, oil, chemicals or rubbish entering rivers and drains. Land pollution includes litter and poorly managed waste. Noise from traffic or loud equipment can also affect people and animals.

Pollution can harm health, reduce the quality of water and soil, damage habitats and block drainage. Plastic bags and other rubbish can be carried into gutters; when drains are blocked, heavy rain may increase local flooding. Burning mixed waste releases smoke and should not be treated as a safe disposal method. The effect depends on the pollutant, its quantity, where it goes and how long organisms are exposed.

## Conservation and responsible action

Conservation means protecting and using natural resources carefully so they remain available and habitats can continue to function. Learners can reduce waste, reuse suitable materials, keep the school compound clean and place rubbish in designated bins. Communities and authorities also have responsibilities: waste collection, safe sewage systems, enforcement of environmental rules and protection of waterways require organised action. A clean-up alone does not solve pollution if waste continues to enter a drain.

Investigate one litter hotspot near school without touching sharp or hazardous waste. Record the type of waste, where it collects and whether a drain is nearby. Propose a response that addresses both the rubbish and its source, such as suitable bins and an agreed collection arrangement. Do not handle medical waste, chemicals or unknown containers; inform a teacher. Conservation is not simply keeping a place attractive. It protects health, water, soil, plants and animals for present and future use.`,
    objective:
      "By the end of the lesson, learners should identify common forms of pollution, explain an effect and propose a safe conservation action.",
    behavioralObjectives: [
      "Name three forms of environmental pollution and give a local example of each.",
      "Explain one pathway by which pollution can affect people or ecosystems.",
      "Recommend a practical conservation response that does not expose learners to hazardous waste.",
    ],
    activity:
      "Map a litter hotspot from a safe distance. Record the waste type and likely pathway, then propose one action to prevent the source and one action for safe collection.",
  },
  "Revision and Assessment: Living Things and the Environment": {
    content: `# Revision and Assessment: Living Things and the Environment

## Connect the ideas

This term's topics explain how organisms are organised and how they interact with their surroundings. Living things carry out life processes and are made of cells. Cells form tissues and organs; roots, stems and leaves perform related functions in a plant. Food contains nutrients, and digestion makes many nutrients small enough to be absorbed. Breathing supplies oxygen to the body, while cellular respiration releases energy from food. Ecosystems connect organisms with water, soil, air and light, and food chains show one route through which food energy passes.

When answering a classification question, state the feature used and give evidence. For instance, an organism with a backbone is a vertebrate; a claim that it is a mammal needs additional evidence, such as hair and feeding its young with milk. In a food chain, arrows point from food to feeder. In a diagram, labels should identify structures accurately rather than merely point to a general area.

## Apply the learning to a school garden

Imagine a garden containing maize, grasshoppers, lizards, earthworms and decomposing leaves. Identify living and non-living components, classify the organisms using visible features, and construct a possible food chain. Explain how plant roots obtain water, how leaves make food and how decomposers return nutrients from dead material. If rubbish blocks the garden drain, describe one likely environmental effect and propose a safe action. A good answer distinguishes what was observed from what is inferred; it does not claim that every lizard eats every insect.

For revision, draw the digestive tract and label the route food follows. Write the word equation for aerobic respiration and explain why breathing and respiration are not synonyms. Review food groups by connecting familiar Nigerian meals to nutrients, without claiming that a single food provides everything. Check spelling of key terms, use full sentences where explanations are requested and show arrows, labels and reasons clearly. Seek teacher guidance for any practical activity involving specimens, waste or exercise.`,
    objective:
      "By the end of revision, learners should connect the term's biological concepts and apply them to an unfamiliar school-garden case.",
    behavioralObjectives: [
      "Summarise the relationship between cells, plant organs and life processes.",
      "Interpret a food chain and distinguish observation from inference.",
      "Answer a mixed set of questions using accurate labels, terms and evidence.",
    ],
    activity:
      "Complete a concept map linking cells, plant organs, nutrition, digestion, respiration and ecosystems. Use the garden case in the note to justify one classification and one conservation decision.",
  },
};

const support = {
  "Living and Non-Living Things": {
    keyTerms: ["living", "non-living", "once living", "life process"],
    commonMistakes: [
      "Movement alone does not establish that something is alive.",
      "Wood is once-living material, but a wooden object is not a living organism.",
    ],
    previousKnowledge:
      "Learners can observe plants, animals, people and common objects around the home and school.",
    quiz: [
      {
        question: "Why is a moving car classified as non-living?",
        options: [
          "Its movement is mechanical and it does not carry out life processes.",
          "It is larger than most organisms.",
          "It moves from one place to another.",
          "It uses energy from fuel.",
        ],
        answer: 0,
      },
      {
        question: "A dry leaf has fallen from a tree. Which classification is most accurate?",
        options: [
          "Once living, because it came from a plant but no longer carries out life processes.",
          "Living, because it has a green colour.",
          "Non-living and never associated with an organism.",
          "An animal, because it can be moved by wind.",
        ],
        answer: 0,
      },
    ],
  },
  "The Cell": {
    keyTerms: ["cell", "cell membrane", "cytoplasm", "nucleus", "chloroplast"],
    commonMistakes: [
      "Magnification enlarges an image; it does not create structures that are not visible.",
      "Typical animal cells do not have a cell wall or chloroplasts.",
    ],
    previousKnowledge:
      "Learners know that living things have parts that perform different functions and have seen plant and animal tissues.",
    quiz: [
      {
        question: "Which statement best describes a cell?",
        options: [
          "The smallest structural and functional unit of a living organism.",
          "A group of organs working together.",
          "A non-living particle found only in soil.",
          "A complete ecosystem in miniature.",
        ],
        answer: 0,
      },
      {
        question: "Which feature is present in a typical plant cell but not a typical animal cell?",
        options: [
          "A cell wall.",
          "Cytoplasm.",
          "A cell membrane.",
          "A nucleus.",
        ],
        answer: 0,
      },
    ],
  },
  "Classification of Living Things": {
    keyTerms: ["classification", "vertebrate", "invertebrate", "identification key"],
    commonMistakes: [
      "Flying is not enough to classify an organism as a bird; bats are mammals.",
      "Use the same observable characteristic consistently when grouping organisms.",
    ],
    previousKnowledge:
      "Learners can name familiar animals and plants and describe visible features such as wings, leaves or a backbone.",
    quiz: [
      {
        question: "What feature separates vertebrates from invertebrates?",
        options: [
          "The presence or absence of a backbone.",
          "Whether the organism can fly.",
          "Whether it lives near water.",
          "Its body colour.",
        ],
        answer: 0,
      },
      {
        question: "Why does a branching key use paired choices?",
        options: [
          "Each choice directs the user to the next feature or identification.",
          "It ranks organisms from best to worst.",
          "It replaces the need to observe the specimen.",
          "It proves that organisms with similar colours are related.",
        ],
        answer: 0,
      },
    ],
  },
  "Parts of a Flowering Plant": {
    keyTerms: ["root", "stem", "leaf", "flower", "photosynthesis", "stomata"],
    commonMistakes: [
      "Roots absorb water and minerals; leaves are the main sites of photosynthesis.",
      "Not every flower develops into a fruit.",
    ],
    previousKnowledge:
      "Learners have seen flowering plants and can identify visible parts such as leaves, stems and flowers.",
    quiz: [
      {
        question: "Which function is mainly associated with roots?",
        options: [
          "Anchoring the plant and absorbing water and minerals.",
          "Making seeds by capturing light.",
          "Transporting pollen to the soil.",
          "Releasing fruit from the stem.",
        ],
        answer: 0,
      },
      {
        question: "What is the main role of stomata in a leaf?",
        options: [
          "They allow gases to move into and out of the leaf.",
          "They anchor the plant in soil.",
          "They absorb minerals directly from the ground.",
          "They form the plant's root system.",
        ],
        answer: 0,
      },
    ],
  },
  "Food and Nutrition": {
    keyTerms: ["nutrient", "carbohydrate", "protein", "vitamin", "mineral", "fibre"],
    commonMistakes: [
      "No single food supplies every nutrient in the right amount.",
      "A food's main nutrient contribution does not mean it contains only that nutrient.",
    ],
    previousKnowledge:
      "Learners can name familiar meals and foods eaten at home, school or in the community.",
    quiz: [
      {
        question: "Which nutrient group is an important source of energy in yam and rice?",
        options: ["Carbohydrates.", "Proteins.", "Minerals.", "Water."],
        answer: 0,
      },
      {
        question: "Why is variety important in a balanced diet?",
        options: [
          "Different foods supply different nutrients and functions.",
          "One food contains every nutrient in the required amount.",
          "Only expensive foods support growth.",
          "Fruits and vegetables replace the need for water.",
        ],
        answer: 0,
      },
    ],
  },
  "The Digestive System": {
    keyTerms: ["digestion", "alimentary canal", "peristalsis", "enzyme", "absorption"],
    commonMistakes: [
      "Breathing and digestion are separate processes.",
      "Most digested nutrients are absorbed through the small intestine, not the large intestine.",
    ],
    previousKnowledge:
      "Learners know that food is chewed and swallowed and can identify the mouth and stomach.",
    quiz: [
      {
        question: "What is the main purpose of digestion?",
        options: [
          "To break complex food into smaller soluble substances that can be absorbed.",
          "To move oxygen from the lungs to the blood.",
          "To make food pass unchanged through the body.",
          "To produce bones from water.",
        ],
        answer: 0,
      },
      {
        question: "Where are most digested nutrients absorbed into the blood?",
        options: [
          "The small intestine.",
          "The oesophagus.",
          "The mouth.",
          "The rectum.",
        ],
        answer: 0,
      },
    ],
  },
  "Breathing and Respiration": {
    keyTerms: ["breathing", "respiration", "inhalation", "exhalation", "diaphragm"],
    commonMistakes: [
      "Breathing moves air; cellular respiration releases energy from food.",
      "Do not describe the lungs as the site where all cellular respiration occurs.",
    ],
    previousKnowledge:
      "Learners have noticed that breathing changes during exercise and know that people need air.",
    quiz: [
      {
        question: "Which statement correctly distinguishes breathing from respiration?",
        options: [
          "Breathing moves air; respiration is a cellular process that releases energy.",
          "Breathing releases energy from glucose; respiration moves the ribs.",
          "They are two names for the same process.",
          "Respiration happens only when a person is running.",
        ],
        answer: 0,
      },
      {
        question: "What happens to the diaphragm during inhalation?",
        options: [
          "It contracts and moves downward.",
          "It contracts and moves upward.",
          "It stops moving permanently.",
          "It closes the windpipe.",
        ],
        answer: 0,
      },
    ],
  },
  "Ecosystems and Food Chains": {
    keyTerms: ["ecosystem", "biotic", "abiotic", "producer", "consumer", "decomposer"],
    commonMistakes: [
      "The sun is an energy source, not a producer in a food chain.",
      "Food-chain arrows point from the food organism to the organism that eats it.",
    ],
    previousKnowledge:
      "Learners have seen plants and animals feeding on one another or sharing a habitat.",
    quiz: [
      {
        question: "In the chain grass → grasshopper → lizard, what does the first arrow show?",
        options: [
          "Food energy moves from grass to the grasshopper that eats it.",
          "The grasshopper produces grass.",
          "The lizard pollinates the grass.",
          "The grass moves toward the lizard.",
        ],
        answer: 0,
      },
      {
        question: "Which is an abiotic component of a pond ecosystem?",
        options: ["Water.", "Algae.", "Fish.", "Bacteria."],
        answer: 0,
      },
    ],
  },
  "Environmental Pollution and Conservation": {
    keyTerms: ["pollution", "air pollution", "water pollution", "conservation", "habitat"],
    commonMistakes: [
      "A one-time clean-up does not prevent pollution if the source remains.",
      "Learners must not handle unknown chemicals, medical waste or sharp rubbish.",
    ],
    previousKnowledge:
      "Learners have seen waste, smoke or blocked drains and can describe ways people use local resources.",
    quiz: [
      {
        question: "How can rubbish in a drain increase flood risk?",
        options: [
          "It can block water flow, especially during heavy rain.",
          "It makes the drain deeper and safer.",
          "It removes all pollutants from the water.",
          "It prevents rain from reaching the ground.",
        ],
        answer: 0,
      },
      {
        question: "Which action addresses pollution more effectively?",
        options: [
          "Prevent waste from entering the drain and arrange safe collection.",
          "Burn mixed waste beside the drain.",
          "Move the waste to an unseen part of the compound.",
          "Ask learners to handle unknown containers.",
        ],
        answer: 0,
      },
    ],
  },
  "Revision and Assessment: Living Things and the Environment": {
    keyTerms: [
      "cell",
      "life process",
      "nutrient",
      "digestion",
      "respiration",
      "ecosystem",
      "conservation",
    ],
    commonMistakes: [
      "Use evidence to support classification instead of relying on appearance alone.",
      "Do not confuse the direction of food-chain arrows or breathing with respiration.",
    ],
    previousKnowledge:
      "Learners have completed the First Term topics on cells, plants, nutrition, digestion, respiration and ecosystems.",
    quiz: [
      {
        question: "Which sequence correctly shows levels of organisation in a multicellular organism?",
        options: [
          "Cell → tissue → organ → organ system.",
          "Organ → cell → tissue → organ system.",
          "Tissue → ecosystem → cell → organ.",
          "Organ system → cell → organ → tissue.",
        ],
        answer: 0,
      },
      {
        question: "Which statement about a school-garden food chain is correct?",
        options: [
          "Arrows show the direction in which food energy is transferred.",
          "Arrows point from the predator to the food it eats.",
          "Only animals can be producers.",
          "A food chain includes only non-living things.",
        ],
        answer: 0,
      },
    ],
  },
};

const countWords = (text) =>
  (text.match(/[\p{L}\p{N}]+(?:['’][\p{L}\p{N}]+)*/gu) ?? []).length;

const course = curriculum.courses?.find(
  (item) => item.id === "jss1-basic-science-and-technology",
);
if (!course) throw new Error("Could not find the JSS1 Basic Science and Technology course.");

const module = course.modules?.find((item) => item.term === "First Term");
if (!module) throw new Error("Could not find the First Term module.");

let updated = 0;
for (const lesson of module.lessons ?? []) {
  const editorial = lessons[lesson.title];
  if (!editorial) throw new Error(`Missing authored content for "${lesson.title}".`);
  const lessonSupport = support[lesson.title];
  if (!lessonSupport) throw new Error(`Missing supporting material for "${lesson.title}".`);
  const wordCount = countWords(editorial.content);
  if (wordCount < 200) {
    throw new Error(`"${lesson.title}" has only ${wordCount} words; at least 200 are required.`);
  }
  lesson.content = editorial.content;
  lesson.objective = editorial.objective;
  lesson.behavioralObjectives = editorial.behavioralObjectives;
  lesson.activity = editorial.activity;
  lesson.previousKnowledge = lessonSupport.previousKnowledge;
  lesson.keyTerms = lessonSupport.keyTerms;
  lesson.commonMistakes = lessonSupport.commonMistakes;
  lesson.quiz = lessonSupport.quiz.map((question, index) => ({
    id: `${lesson.id}-editorial-jss1-q${index + 1}`,
    ...question,
  }));
  lesson.instructionalMaterials = [
    "Chalkboard or whiteboard",
    "Locally available plant or food examples, where safe",
    "Teacher-prepared diagrams or picture cards",
    "Learner notebooks and pencils",
  ];
  lesson.summary = editorial.content
    .replace(/^#.+\n+/, "")
    .replace(/^##.+\n+/gm, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, 320);
  lesson.contentVersion = "textbook-jss1-basic-science-first-term-1";
  updated += 1;
}

if (updated !== 10) throw new Error(`Expected 10 lessons, updated ${updated}.`);

if (applyChanges) {
  await fs.writeFile(curriculumPath, `${JSON.stringify(curriculum, null, 2)}\n`, "utf8");
}

console.log(
  JSON.stringify(
    {
      mode: applyChanges ? "apply" : "dry-run",
      course: course.title,
      class: course.level,
      term: module.term,
      updatedLessons: updated,
      lessonWordCounts: module.lessons.map((lesson) => ({
        title: lesson.title,
        words: countWords(lessons[lesson.title].content),
      })),
    },
    null,
    2,
  ),
);
