#!/usr/bin/env python3
"""ULTRA-FAST NERDC 2026 Course Builder (~30-60 seconds for all 180 courses).

Speed optimizations:
1. Persistent HTTP/1.1 Keep-Alive connection pool (eliminates repeated TLS handshakes).
2. Single-roundtrip MediaWiki generator=search + exchars=8500 (cuts payload size by 85%).
3. Pre-deduplicated global topic queue across 20 concurrent workers.
4. Pre-tokenized local migration pool (<0.2s matching against existing output/courses).
"""
import argparse
import concurrent.futures
import http.client
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.parse
from pathlib import Path

USER_AGENT = "NERDCTurboBuilder/4.0 (https://github.com; peterakinwale326@gmail.com) Python/3"
SRC_DIR = Path("output/courses")
OUT_DIR = Path("output/nerdc_2026")
CACHE_FILE = Path(".nerdc_cache.json")

TERMS = ["First Term", "Second Term", "Third Term"]
LESSONS_PER_TOPIC = 2
TEST_Q_COUNT = 25
EXAM_Q_COUNT = 50
MAX_CHARS = 8500

SUBJECTS = {
    "ENG": ("English Studies", "General", "Core"),
    "MTH": ("Mathematics", "General", "Core"),
    "ISC": ("Intermediate Science", "General", None),
    "DGT": ("Digital Technologies", "General", "Core"),
    "PHE": ("Physical and Health Education", "General", None),
    "HIS": ("Nigerian History", "General", "Art"),
    "SCS": ("Social and Citizenship Studies", "General", None),
    "CHS": ("Citizenship and Heritage Studies", None, "Core"),
    "CCA": ("Cultural and Creative Arts", "General", None),
    "BUS": ("Business Studies", "General", None),
    "CRS": ("Christian Religious Studies", "Religion", "Art"),
    "ISL": ("Islamic Studies", "Religion", "Art"),
    "HAU": ("Hausa", "Languages", "Art"),
    "IGB": ("Igbo", "Languages", "Art"),
    "YOR": ("Yoruba", "Languages", "Art"),
    "FRE": ("French", "Languages", "Art"),
    "ARB": ("Arabic", "Languages", "Art"),
    "SPV": ("Solar PV Installation and Maintenance", "Trades", "Trades"),
    "FDG": ("Fashion Design and Garment Making", "Trades", "Trades"),
    "LVS": ("Livestock Farming", "Trades", "Trades"),
    "BTY": ("Beauty and Cosmetology", "Trades", "Trades"),
    "CHG": ("Computer Hardware and GSM Repairs", "Trades", "Trades"),
    "HRT": ("Horticulture and Crop Production", "Trades", "Trades"),
    "BIO": ("Biology", None, "Science"),
    "CHM": ("Chemistry", None, "Science"),
    "PHY": ("Physics", None, "Science"),
    "AGR": ("Agriculture", None, "Science"),
    "FMT": ("Further Mathematics", None, "Science"),
    "PED": ("Physical Education", None, "Science"),
    "HED": ("Health Education", None, "Science"),
    "FDN": ("Foods and Nutrition", None, "Science"),
    "GEO": ("Geography", None, "Science"),
    "TDR": ("Technical Drawing", None, "Science"),
    "LIT": ("Literature in English", None, "Art"),
    "GOV": ("Government", None, "Art"),
    "VAR": ("Visual Arts", None, "Art"),
    "MUS": ("Music", None, "Art"),
    "HMG": ("Home Management", None, "Art"),
    "CAT": ("Catering Craft", None, "Art"),
    "ACC": ("Accounting", None, "Commercial"),
    "COM": ("Commerce", None, "Commercial"),
    "MKT": ("Marketing", None, "Commercial"),
    "ECO": ("Economics", None, "Commercial"),
}

SS_NAME_OVERRIDE = {"ENG": "English Language", "MTH": "General Mathematics"}

NERDC_TOPICS = {
    "HIS-JSS1": [["Meaning and Sources of History", "Importance of History in Nigeria", "Nok Culture"], ["Igbo-Ukwu Civilization", "Ife Art and History", "Kingdom of Benin"], ["Kanem-Bornu Empire", "Hausa Kingdoms", "Oyo Empire"]],
    "HIS-JSS2": [["Non-Centralized States in Nigeria", "Pre-Colonial Igbo Society", "Tiv and Ijaw Societies"], ["Trans-Saharan Trade", "Early European Contact with Nigeria", "Trans-Atlantic Slave Trade"], ["Abolition of Slave Trade", "Legitimate Trade in Nigeria", "Christian Missionaries in Nigeria"]],
    "HIS-JSS3": [["British Conquest of Nigeria", "Royal Niger Company", "Amalgamation of Nigeria 1914"], ["Colonial Administration in Nigeria", "Indirect Rule System", "Rise of Nigerian Nationalism"], ["Nigerian Independence 1960", "First Nigerian Republic", "Nigerian Civil War"]],
    "HIS-SS1": [["Historiography and Historical Sources", "Land and Peoples of Nigeria", "Early Centres of Civilization in Nigeria"], ["Hausa States and Kanem-Bornu", "Yoruba States and Benin Empire", "Igbo and Niger Delta City-States"], ["Pre-Colonial Economy of Nigeria", "Inter-Group Relations in Nigeria", "Islam in Nigeria"]],
    "HIS-SS2": [["Sokoto Caliphate", "Yoruba Civil Wars of the 19th Century", "Benin Kingdom in the 19th Century"], ["European Exploration of Nigeria", "British Colonization of Southern Nigeria", "Conquest of Northern Nigeria"], ["Colonial Economy of Nigeria", "Social Developments Under Colonial Rule", "Constitutional Developments in Nigeria"]],
    "HIS-SS3": [["Nigerian Nationalist Movements", "Decolonization and Independence", "First Republic Politics"], ["Military Rule in Nigeria", "Causes and Effects of the Nigerian Civil War", "Second and Third Republics"], ["Fourth Republic of Nigeria", "Nigeria Foreign Policy", "ECOWAS and African Union"]],
    "GOV-SS1": [["Meaning and Scope of Government", "Power Authority and Legitimacy", "Democracy and Forms of Government"], ["Arms of Government", "Separation of Powers", "Rule of Law and Human Rights"], ["Constitution and Constitutionalism", "Political Parties", "Pressure Groups and Public Opinion"]],
    "GOV-SS2": [["Electoral Systems and INEC", "Civil Service in Nigeria", "Public Corporations"], ["Local Government Administration in Nigeria", "Pre-Colonial Political Systems in Nigeria", "Colonial Administration in West Africa"], ["Nationalism in Nigeria", "Clifford and Richards Constitutions", "Macpherson Constitution 1951"]],
    "GOV-SS3": [["Lyttleton and Independence Constitutions", "Republican and 1999 Nigerian Constitutions", "Federalism in Nigeria"], ["Revenue Allocation in Nigeria", "Minority Issues and State Creation", "Military Intervention in Politics"], ["Nigeria Foreign Policy", "ECOWAS and African Union", "United Nations and Commonwealth"]],
    "CHS-SS1": [["Values and Citizenship Education", "Nationalism and Patriotism in Nigeria", "Nigerian National Symbols"], ["Representative Democracy", "Rule of Law", "Fundamental Human Rights in Nigeria"], ["Cultism Prevention in Schools", "Drug Abuse Prevention", "Youth Empowerment in Nigeria"]],
    "CHS-SS2": [["Duties and Obligations of Citizens", "Nigerian Traditional Culture and Heritage", "National Consciousness and Unity"], ["Capitalist Democracy", "Political Apathy", "Popular Participation in Politics"], ["Human Trafficking Prevention", "Public Service in Nigeria", "Civil Society Organizations"]],
    "CHS-SS3": [["Characteristics of Human Rights", "Overcoming Political Apathy", "Public Service Reforms in Nigeria"], ["Democratic Consolidation", "Constitutional Democracy", "Inter-Communal Conflict Resolution"], ["Cultural Heritage Preservation in Nigeria", "Global Citizenship", "Sustainable Development Goals"]],
    "SCS-JSS1": [["Meaning and Scope of Social Studies", "Family as a Primary Social Group", "Nigerian Culture and Values"], ["Agents of Socialization", "National Unity and Integration in Nigeria", "Nigerian National Symbols"], ["Citizenship Rights and Duties", "Road Safety in Nigeria", "Environmental Problems in Nigeria"]],
    "SCS-JSS2": [["Social Issues in Nigeria", "Cultism and Drug Abuse", "Poverty Alleviation in Nigeria"], ["Leadership and Followership", "Constitution of Nigeria", "Rule of Law"], ["Science Technology and Society", "Transportation and Communication in Nigeria", "Savings and Investment"]],
    "SCS-JSS3": [["Human Trafficking in Nigeria", "Harmful Traditional Practices", "Peace and Conflict Resolution"], ["National Economy of Nigeria", "Sectors of the Nigerian Economy", "Economic Reforms in Nigeria"], ["Global Communication Networks", "International Organizations", "Population Growth in Nigeria"]],
    "ENG-JSS1": [["Parts of Speech Nouns and Pronouns", "Verbs and Tenses", "Adjectives and Adverbs"], ["Prepositions and Conjunctions", "Sentence Structure", "Punctuation Marks"], ["Active and Passive Voice", "Direct and Indirect Speech", "Narrative and Informal Letter Writing"]],
    "ENG-JSS2": [["Phrases and Clauses", "Types of Sentences", "Synonyms and Antonyms"], ["Modal Auxiliary Verbs", "Question Tags", "Formal Letter and Summary Writing"], ["Figures of Speech", "Idioms and Proverbs", "Oral English Vowels and Consonants"]],
    "ENG-JSS3": [["Subject Verb Agreement Concord", "Complex Sentences", "Expository Essay Writing"], ["Reported Speech", "Prefixes and Suffixes", "Article and Summary Writing"], ["Stress and Intonation", "Revision of Tenses", "Reading Comprehension Skills"]],
    "ENG-SS1": [["Noun and Verb Phrases", "Tenses and Aspect", "Narrative and Descriptive Essays"], ["Adjectival and Adverbial Clauses", "Summary Writing Techniques", "Formal and Informal Letters"], ["Monophthongs and Diphthongs", "Idiomatic Expressions", "Comprehension Passage Analysis"]],
    "ENG-SS2": [["Rules of Concord", "Conditional Clauses", "Argumentative and Expository Essays"], ["Word Formation Processes", "Speech and Report Writing", "Register and Vocabulary"], ["Consonant Clusters and Stress", "Critical Reading", "Figures of Speech"]],
    "ENG-SS3": [["Complex Grammatical Structures", "WAEC Summary Writing Practice", "Continuous Writing Mastery"], ["Rhyme Stress and Intonation", "Comprehension Inference Skills", "Common Errors in English"], ["Essay Formats Revision", "Vocabulary in Context", "Editing and Proofreading"]],
    "LIT-SS1": [["Introduction to Literature", "Genres of Literature", "Elements of Prose"], ["Elements of Drama", "Elements of Poetry", "Figures of Speech in Literature"], ["African Oral Literature", "Literary Appreciation", "Characterization and Theme"]],
    "LIT-SS2": [["African Prose Analysis", "Non-African Prose Analysis", "Narrative Techniques"], ["African Drama Analysis", "Non-African Drama Analysis", "Dramatic Techniques"], ["African Poetry Analysis", "Non-African Poetry Analysis", "Poetic Devices"]],
    "LIT-SS3": [["Unseen Prose Appreciation", "Unseen Poetry Appreciation", "Comparative Literary Themes"], ["Tragedy and Comedy", "Symbolism and Imagery", "Critical Essay Writing"], ["Revision of African Texts", "Revision of Non-African Texts", "Literary Terms"]],
    "MTH-JSS1": [["Whole Numbers and Place Value", "Factors Multiples LCM and HCF", "Fractions and Decimals"], ["Basic Algebraic Expressions", "Simple Linear Equations", "Angles and Plane Shapes"], ["Perimeter and Area of Plane Shapes", "Volume of Cubes and Cuboids", "Statistics Mean Median Mode"]],
    "MTH-JSS2": [["Directed Numbers and Integers", "Standard Form and Indices", "Approximation and Estimation"], ["Algebraic Factorization", "Linear Inequalities", "Pythagoras Theorem"], ["Triangles and Polygons", "Angles of Elevation and Depression", "Probability Basics"]],
    "MTH-JSS3": [["Binary Number System", "Simultaneous Linear Equations", "Change of Subject of Formula"], ["Direct and Inverse Variation", "Similar Triangles", "Trigonometry Sine Cosine Tangent"], ["Surface Area and Volume of Cylinders and Cones", "Measures of Central Tendency", "Probability"]],
    "MTH-SS1": [["Number Bases", "Indices and Logarithms", "Sets and Venn Diagrams"], ["Quadratic Equations", "Logical Reasoning", "Trigonometric Ratios"], ["Mensuration of Plane and Solid Shapes", "Deductive Geometry Proofs", "Grouped Data Statistics"]],
    "MTH-SS2": [["Logarithm Calculations", "Sequences and Series AP and GP", "Linear Inequalities in Two Variables"], ["Algebraic Fractions", "Circle Theorems", "Sine and Cosine Rules"], ["Bearings and Distances", "Measures of Dispersion", "Probability"]],
    "MTH-SS3": [["Surds", "Matrices and Determinants", "Coordinate Geometry"], ["Differentiation Calculus", "Integration Calculus", "Longitude and Latitude"], ["Financial Mathematics", "Statistical Graphs", "Geometry and Algebra Revision"]],
    "FMT-SS1": [["Sets and Functions", "Indices and Logarithms", "Surds and Polynomials"], ["Sequences and Series", "Linear Inequalities", "Trigonometric Functions"], ["Coordinate Geometry", "Vectors in Two Dimensions", "Measures of Central Tendency"]],
    "FMT-SS2": [["Quadratic Functions", "Remainder and Factor Theorems", "Binomial Theorem"], ["Differentiation Rules", "Applications of Differentiation", "Trigonometric Identities"], ["Equation of a Circle", "Permutations and Combinations", "Probability Distributions"]],
    "FMT-SS3": [["Integration Techniques", "Definite Integrals", "Differential Equations"], ["Matrices and Linear Transformations", "Vectors and Mechanics", "Statics and Dynamics"], ["Correlation and Regression", "Binomial and Normal Distributions", "Linear Programming"]],
    "ISC-JSS1": [["Living and Non-Living Things", "Human Reproductive System", "Sanitation and Personal Hygiene"], ["States of Matter", "Forms and Conversion of Energy", "Renewable and Non-Renewable Energy"], ["Forces and Gravitation", "Solar System", "Environmental Pollution"]],
    "ISC-JSS2": [["Human Digestive System", "Human Circulatory System", "Respiration in Humans"], ["Elements Compounds and Mixtures", "Chemical Symbols and Formulas", "Work Energy and Power"], ["Heat Transfer", "Crude Oil and Petrochemicals", "Habitat and Adaptation"]],
    "ISC-JSS3": [["Human Nervous System", "Sense Organs", "Heredity and Family Traits"], ["Acids Bases and Salts", "Metals and Non-Metals", "Electrical Energy and Circuits"], ["Magnetism", "Radioactivity", "Scientific Method"]],
    "BIO-SS1": [["Cell Structure and Function", "Classification of Living Things", "Diffusion and Osmosis"], ["Photosynthesis in Plants", "Animal Nutrition", "Transport System in Plants and Animals"], ["Cellular Respiration", "Excretion", "Ecology and Ecosystems"]],
    "BIO-SS2": [["Digestive System", "Human Circulatory System", "Respiratory System"], ["Excretory System", "Skeletal and Muscular Systems", "Reproduction in Plants and Animals"], ["Ecological Management", "Conservation of Natural Resources", "Crop Pests and Diseases"]],
    "BIO-SS3": [["Nervous Coordination", "Sense Organs", "Endocrine System and Hormones"], ["Homeostasis", "Genetics and Heredity", "Variation in Population"], ["Evolution", "Adaptation for Survival", "Microorganisms and Health"]],
    "CHM-SS1": [["Introduction to Chemistry", "Particulate Nature of Matter", "Atomic Structure"], ["Periodic Table", "Chemical Bonding", "Stoichiometry and Mole Concept"], ["Gas Laws", "Acids Bases and Salts", "Water and Solutions"]],
    "CHM-SS2": [["Rate of Chemical Reaction", "Chemical Equilibrium", "Oxidation and Reduction Redox"], ["Electrolysis", "Halogens and Nitrogen", "Sulfur and Its Compounds"], ["Hydrocarbons Alkanes Alkenes Alkynes", "Alkanols and Alkanoic Acids", "Petroleum Chemistry"]],
    "CHM-SS3": [["Metals and Their Compounds", "Iron Extraction and Alloys", "Fats Oils and Soap"], ["Carbohydrates and Proteins", "Polymers and Plastics", "Qualitative Chemical Analysis"], ["Quantitative Volumetric Analysis", "Nuclear Chemistry", "Environmental Chemistry"]],
    "PHY-SS1": [["Measurement and Units", "Scalars and Vectors", "Linear Motion"], ["Newton Laws of Motion", "Work Energy and Power", "Heat and Temperature"], ["Thermal Expansion", "Electrostatics", "Elasticity of Matter"]],
    "PHY-SS2": [["Equilibrium of Forces", "Simple Harmonic Motion", "Linear Momentum"], ["Mechanical Waves", "Sound Waves", "Reflection and Refraction of Light"], ["Lenses and Optical Instruments", "Gas Laws", "Specific Heat Capacity and Latent Heat"]],
    "PHY-SS3": [["Electromagnetic Spectrum", "Gravitational Field", "Electric Field and Potential"], ["Current Electricity and Circuits", "Magnetic Field", "Electromagnetic Induction"], ["Alternating Current Circuits", "Atomic and Nuclear Physics", "Semiconductors and Electronics"]],
    "AGR-SS1": [["Importance of Agriculture in Nigeria", "Agricultural Ecology", "Rock and Soil Formation"], ["Soil Composition and Properties", "Farm Machinery and Implements", "Farm Surveying and Planning"], ["Crop Production Practices", "Husbandry of Selected Crops", "Forestry and Wildlife Conservation"]],
    "AGR-SS2": [["Soil Fertility and Plant Nutrients", "Irrigation and Drainage", "Weeds and Weed Control"], ["Crop Pests and Diseases", "Anatomy and Physiology of Farm Animals", "Animal Reproduction"], ["Livestock Management", "Animal Nutrition", "Pasture and Forage Crops"]],
    "AGR-SS3": [["Animal Health and Diseases", "Aquaculture Fish Farming", "Apiculture Beekeeping"], ["Agricultural Economics and Farm Records", "Agricultural Marketing in Nigeria", "Agricultural Financing and Credit"], ["Agricultural Extension", "Biotechnology in Agriculture", "Food Security in Nigeria"]],
    "GEO-SS1": [["Earth and the Solar System", "Rocks and Landforms", "Weathering and Mass Wasting"], ["Weather and Climate", "Map Reading and Interpretation", "Geography of Nigeria Relief and Drainage"], ["Climate and Vegetation of Nigeria", "Population of Nigeria", "Settlement Patterns"]],
    "GEO-SS2": [["Internal Processes of the Earth", "Rivers and Coastal Landforms", "Glacial and Desert Landforms"], ["Climatic Classification", "Environmental Resources", "Agriculture in Nigeria"], ["Transportation and Communication in Nigeria", "Manufacturing Industries in Nigeria", "Trade in Nigeria"]],
    "GEO-SS3": [["Earthquakes and Volcanism", "Remote Sensing and GIS", "Soil Erosion and Desertification"], ["ECOWAS Regional Cooperation", "World Population Distribution", "International Trade"], ["Tourism in Nigeria", "Statistical Diagrams in Geography", "Environmental Conservation"]],
    "ECO-SS1": [["Basic Concepts of Economics", "Economic Systems", "Tools of Economic Analysis"], ["Theory of Production", "Division of Labour and Specialization", "Business Organizations"], ["Population Theories", "Labour Market", "Agriculture and Industrialization in Nigeria"]],
    "ECO-SS2": [["Theory of Demand", "Theory of Supply", "Market Equilibrium Price Determination"], ["Elasticity of Demand and Supply", "Theory of Cost and Revenue", "Market Structures"], ["Money and Inflation", "Central Bank of Nigeria and Financial Institutions", "Public Finance and Taxation"]],
    "ECO-SS3": [["National Income Accounting", "International Trade and Balance of Payments", "Economic Growth and Development"], ["Petroleum and the Nigerian Economy", "Nigerian Economic Development Plans", "International Economic Organizations"], ["Human Capital Development", "Fiscal and Monetary Policy", "Contemporary Economic Issues in Nigeria"]],
    "DGT-JSS1": [["History of Computers", "Generations of Computers", "Input and Output Devices"], ["Central Processing Unit", "Computer Memory and Storage", "Operating Systems"], ["Word Processing Basics", "Computer Ethics and Safety", "Internet Basics"]],
    "DGT-JSS2": [["Computer Software Types", "Binary Number System", "Computer Networks LAN and WAN"], ["Spreadsheet Basics", "Presentation Software", "Email and Online Communication"], ["Cybersecurity and Online Safety", "Digital Citizenship", "Information Processing"]],
    "DGT-JSS3": [["Database Concepts", "Computer Programming Basics", "Flowcharts and Algorithms"], ["Web Design HTML Basics", "Digital Divide", "Computer Viruses and Antivirus"], ["Data Representation", "Cloud Computing Basics", "ICT Career Opportunities"]],
    "DGT-SS1": [["Data and Information", "Computing Devices", "Computer Hardware Architecture"], ["Logic Gates", "Operating System Functions", "Advanced Word Processing"], ["Spreadsheet Formulas and Charts", "Network Topologies", "Internet and Web Browsers"]],
    "DGT-SS2": [["Database Management Systems", "SQL Basics", "Systems Development Life Cycle"], ["Algorithms and Pseudocode", "Programming Concepts", "Computer Security and Encryption"], ["Graphics and Multimedia", "Data Communication", "Emerging Technologies"]],
    "DGT-SS3": [["Network Cables and Connectors", "Database Security", "Programming Structures"], ["Artificial Intelligence Basics", "Cloud Computing and Big Data", "ICT Laws and Ethics"], ["Website Development", "Hardware and Software Troubleshooting", "Digital Entrepreneurship"]],
    "ACC-SS1": [["Introduction to Financial Accounting", "Accounting Equation", "Source Documents and Subsidiary Books"], ["Cash Book", "Ledger and Trial Balance", "Bank Reconciliation Statement"], ["Correction of Errors", "Trading Profit and Loss Account", "Statement of Financial Position Balance Sheet"]],
    "ACC-SS2": [["Depreciation of Fixed Assets", "Control Accounts", "Single Entry and Incomplete Records"], ["Accounts of Non-Profit Organizations", "Partnership Accounts", "Manufacturing Accounts"], ["Consignment Accounts", "Joint Venture Accounts", "Departmental Accounts"]],
    "ACC-SS3": [["Company Accounts Share Capital", "Final Accounts of Limited Liability Companies", "Accounting Ratios"], ["Purchase of Business", "Public Sector Accounting", "Stock Valuation"], ["Contract Accounts", "Hire Purchase Accounts", "Interpretation of Financial Statements"]],
    "COM-SS1": [["Meaning and Scope of Commerce", "Occupation and Production", "Home Trade Retail and Wholesale"], ["Foreign Trade", "Foreign Trade Documents", "Customs and Excise"], ["Sole Proprietorship", "Partnership Business", "Money and Banking"]],
    "COM-SS2": [["Limited Liability Companies", "Public Enterprises", "Cooperative Societies"], ["Trade Associations", "Transportation", "Communication"], ["Advertising", "Insurance", "Warehousing"]],
    "COM-SS3": [["Nigerian Stock Exchange and Capital Market", "Business Finance", "Consumer Protection"], ["Commercialization and Privatization", "ECOWAS Economic Groupings", "Business Management"], ["Contract Law Basics", "Credit Instruments", "E-Commerce"]],
    "MKT-SS1": [["Introduction to Marketing", "Marketing Concepts", "Market Segmentation"], ["Consumer Behavior", "Marketing Mix 4Ps", "Product Classification"], ["Pricing Strategies", "Channels of Distribution", "Promotion and Advertising"]],
    "MKT-SS2": [["Marketing Research", "Product Life Cycle", "Branding and Packaging"], ["Personal Selling", "Sales Promotion", "Public Relations"], ["Warehousing and Transportation", "Retailing and Wholesaling", "Agricultural Marketing"]],
    "MKT-SS3": [["International Marketing", "Digital Marketing", "Marketing Plan"], ["Customer Relationship Management", "Service Marketing", "Marketing Ethics"], ["Entrepreneurship in Marketing", "Export Promotion in Nigeria", "Distribution Logistics"]],
    "CRS-JSS1": [["Creation Story in Genesis", "Disobedience and Consequences", "Call of Abraham"], ["Joseph in Egypt", "Moses and the Exodus", "Ten Commandments"], ["Leadership of Joshua", "Deborah and Gideon", "Birth of Jesus"]],
    "CRS-JSS2": [["Baptism and Temptation of Jesus", "Call of the Disciples", "Sermon on the Mount"], ["Parables of Jesus", "Miracles of Jesus", "Passion and Crucifixion of Jesus"], ["Resurrection of Jesus", "Ascension and Pentecost", "Early Church in Jerusalem"]],
    "CRS-JSS3": [["Promise of the Holy Spirit", "Fellowship in the Early Church", "Persecution of Early Christians"], ["Conversion of Paul", "Missionary Journeys of Paul", "Council of Jerusalem"], ["Christian Living in the Community", "Peaceful Coexistence", "Dignity of Labour"]],
    "CRS-SS1": [["Jesus as the Lamb and Door", "Jesus as the Good Shepherd", "Justification by Faith"], ["New Life in Christ", "Sonship and Faith", "Spiritual Gifts"], ["Forgiveness and Humility", "Effective Prayer", "Civic Responsibility"]],
    "CRS-SS2": [["Sovereignty of God", "Covenant with Abraham and Israel", "Leadership of Joseph and Moses"], ["Parental Responsibility Eli and Samuel", "Consequences of Disobedience Saul", "Friendship David and Jonathan"], ["Greed and Its Effects Ahab and Gehazi", "Supremacy of God Elijah", "Religious Reforms of Josiah"]],
    "CRS-SS3": [["Baptism and Temptation of Jesus", "Call to Discipleship", "Mission of the Twelve and Seventy"], ["Trial Death and Resurrection of Jesus", "Holy Spirit at Pentecost", "Opposition to the Gospel"], ["Social Justice Amos", "Holiness and Divine Call Isaiah", "Divine Love Hosea"]],
    "ISL-JSS1": [["Surah Al-Fatihah", "Articles of Faith in Islam", "Five Pillars of Islam"], ["Cleanliness Taharah and Wudu", "Salat Daily Prayers", "Life of Prophet Muhammad in Makkah"], ["Call to Prophethood", "Hijrah to Madinah", "Good Moral Conduct in Islam"]],
    "ISL-JSS2": [["Surah Al-Ikhlas and Al-Falaq", "Zakat Almsgiving", "Sawm Fasting in Ramadan"], ["Hajj Pilgrimage", "Rightly Guided Caliphs Abu Bakr and Umar", "Hadith and Sunnah"], ["Obedience to Parents", "Honesty and Trustworthiness", "Prohibition of Intoxicants"]],
    "ISL-JSS3": [["Surah Al-Asr and Al-Kawthar", "Caliphs Uthman and Ali", "Compilation of the Quran"], ["Attributes of Allah", "Marriage in Islam", "Rights of Women in Islam"], ["Islamic Moral Values", "Peaceful Coexistence in Islam", "Sadaqah Voluntary Charity"]],
    "ISL-SS1": [["Revelation and Preservation of the Quran", "Tafsir and Hadith Sciences", "Tawhid Islamic Monotheism"], ["Detailed Study of Salat", "Zakat and Economic Welfare", "Pre-Islamic Arabia Jahiliyyah"], ["Prophet Muhammad in Madinah", "Treaty of Hudaybiyyah", "Conquest of Makkah"]],
    "ISL-SS2": [["Selected Surahs of the Quran", "Six Authentic Collections of Hadith", "Shariah Islamic Law"], ["Khulafa ar-Rashidun Administration", "Spread of Islam to West Africa", "Islam in Nigeria"], ["Uthman dan Fodio and Sokoto Caliphate", "Islamic Banking and Finance", "Family Law in Islam"]],
    "ISL-SS3": [["Quranic Teachings on Leadership", "Selected Hadith of An-Nawawi", "Ijtihad and Qiyas"], ["Muslim Contributions to Science and Civilization", "Kanem-Bornu Islamic Scholarship", "Moral Challenges in Modern Society"], ["Human Rights in Islam", "Environmental Conservation in Islam", "Quran and Hadith Revision"]],
}

FALLBACK_TOPICS = {
    "PHE": [["Physical Fitness and Body Conditioning", "Athletics Track and Field Events", "First Aid and Safety Education"], ["Ball Games Football and Basketball", "Personal and Community Health", "Nutrition and Sports"], ["Communicable and Non-Communicable Diseases", "Recreation and Leisure", "Drug Education"]],
    "CCA": [["Introduction to Cultural and Creative Arts", "Elements and Principles of Design", "Drawing and Shading"], ["Rudiments of Music", "Nigerian Traditional Musical Instruments", "Drama and Theatre"], ["Crafts Tie and Dye", "Nigerian Traditional Art", "Dance and Choreography"]],
    "BUS": [["Introduction to Business Studies", "Office Practice and Correspondence", "Aids to Trade"], ["Bookkeeping and Double Entry", "Journals and Ledgers", "Entrepreneurship"], ["Consumer Rights and Protection", "Keyboarding and Shorthand", "Banking and Insurance"]],
    "HAU": [["Hausa Alphabets and Phonology", "Hausa Nouns and Verbs", "Greetings and Culture"], ["Hausa Comprehension", "Hausa Oral Literature", "Proverbs and Idioms"], ["Hausa Essay Writing", "Hausa Traditional Institutions", "Hausa Poetry"]],
    "IGB": [["Igbo Alphabets and Tone Marks", "Igbo Nouns and Pronouns", "Igbo Culture and Traditions"], ["Igbo Comprehension", "Igbo Oral Literature", "Igbo Proverbs and Idioms"], ["Igbo Essay Writing", "Igbo Traditional Governance", "Igbo Poetry"]],
    "YOR": [["Yoruba Alphabets and Tone Marks", "Yoruba Nouns and Verbs", "Yoruba Culture and Greetings"], ["Yoruba Comprehension", "Yoruba Oral Literature", "Yoruba Proverbs and Idioms"], ["Yoruba Essay Writing", "Yoruba Traditional Institutions", "Yoruba Poetry"]],
    "FRE": [["French Alphabets and Greetings", "French Articles and Nouns", "Present Tense Verbs"], ["Numbers Time and Dates in French", "Family and School Vocabulary", "French Comprehension"], ["French Composition", "Francophone West Africa", "French Conversation"]],
    "ARB": [["Arabic Alphabets and Vowels", "Arabic Nouns and Pronouns", "Basic Arabic Conversation"], ["Arabic Verbs and Tenses", "Reading Comprehension", "Arabic Numbers and Time"], ["Arabic Composition", "Arabic Literature", "Grammar Revision"]],
    "SPV": [["Fundamentals of Solar Energy", "Solar Photovoltaic Cells and Modules", "Electrical Safety"], ["Batteries and Charge Controllers", "Solar Inverters", "System Sizing and Load Calculation"], ["Solar PV Installation", "Maintenance and Troubleshooting", "Solar Entrepreneurship"]],
    "FDG": [["Introduction to Fashion Design", "Sewing Tools and Equipment", "Textiles and Fabrics"], ["Body Measurements", "Pattern Drafting Basics", "Garment Construction"], ["Nigerian Traditional Attire", "Finishing and Alterations", "Fashion Business"]],
    "LVS": [["Introduction to Livestock Farming", "Poultry Farming", "Goat and Sheep Rearing"], ["Cattle Production", "Animal Housing and Hygiene", "Animal Feeds and Nutrition"], ["Livestock Diseases and Vaccination", "Breeding and Reproduction", "Livestock Marketing"]],
    "BTY": [["Personal Hygiene and Salon Safety", "Skin Care and Facial Treatment", "Hair Structure and Care"], ["Hair Braiding and Styling", "Manicure and Pedicure", "Makeup Artistry"], ["Cosmetic Chemistry Basics", "Customer Service", "Salon Management"]],
    "CHG": [["Computer Hardware Components", "Motherboard CPU and RAM", "Power Supply and Storage"], ["PC Assembly and Disassembly", "Operating System Installation", "Mobile Phone Architecture"], ["GSM Hardware Diagnostics", "Soldering and Rework", "Troubleshooting and Repair Business"]],
    "HRT": [["Introduction to Horticulture", "Nursery Establishment", "Soil Preparation and Composting"], ["Vegetable Crop Production", "Fruit Tree Cultivation", "Ornamental Gardening"], ["Pest and Disease Control", "Harvesting and Post-Harvest Handling", "Agribusiness"]],
    "PED": [["Anatomy and Physiology in Sports", "Physical Fitness Components", "Track and Field Athletics"], ["Ball and Racket Games", "Sports Injuries and First Aid", "Kinesiology"], ["Sports Psychology", "Organization of Sports", "Doping in Sports"]],
    "HED": [["Personal and Environmental Health", "Human Anatomy and Systems", "Nutrition and Diet"], ["Communicable Diseases", "Non-Communicable Diseases", "Mental and Emotional Health"], ["First Aid and Emergency Care", "Substance Abuse Prevention", "Community Health Services"]],
    "FDN": [["Introduction to Foods and Nutrition", "Carbohydrates Proteins and Fats", "Vitamins and Minerals"], ["Kitchen Equipment and Safety", "Methods of Cooking", "Meal Planning"], ["Food Preservation and Storage", "Nigerian Traditional Dishes", "Catering Management"]],
    "TDR": [["Drawing Instruments and Materials", "Lines Lettering and Dimensioning", "Geometrical Construction"], ["Orthographic Projection", "Isometric Drawing", "Sectional Views"], ["Building Drawing Basics", "Mechanical Engineering Drawing", "CAD Fundamentals"]],
    "VAR": [["Elements and Principles of Art", "Drawing and Perspective", "Painting Techniques"], ["Sculpture and Ceramics", "Nigerian Traditional Art Nok Ife Benin", "Contemporary Nigerian Art"], ["Graphics and Printmaking", "Textile Design", "Art Appreciation"]],
    "MUS": [["Musical Notation and Staff", "Scales Keys and Intervals", "Rhythm and Time Signatures"], ["Harmony and Chords", "Nigerian Traditional Music", "Western Music History"], ["Musical Instruments", "Sight Singing and Ear Training", "Music Composition"]],
    "HMG": [["Introduction to Home Management", "Family Living and Resources", "Housing and Interior Decoration"], ["Home Maintenance and Sanitation", "Consumer Education", "Laundry and Clothing Care"], ["Child Development and Care", "Family Budgeting", "Home Entrepreneurship"]],
    "CAT": [["Introduction to Catering Craft", "Kitchen Hygiene and Food Safety", "Catering Equipment"], ["Menu Planning", "Food Preparation Methods", "Beverage Service"], ["Nigerian and Continental Dishes", "Costing and Control", "Hospitality Management"]],
}

BAD_TITLE_SUBSTRINGS = (
    "quebec", "hampton roads", "content scramble system", "african-american vernacular",
    "african american vernacular", "list of", "index of", "outline of", "disambiguation",
    "table of contents", "template:", "category:"
)
STOPWORDS = {"and", "the", "of", "to", "in", "a", "an", "for", "on", "with", "introduction", "basics", "nigeria", "nigerian"}

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

def tokens(text):
    return {w for w in re.findall(r"\w+", text.lower()) if w not in STOPWORDS and len(w) > 2}

class DiskCache:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.data = {}
        if path.exists():
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                self.data = {}

    def get(self, key):
        with self.lock:
            return self.data.get(key)

    def set(self, key, val):
        with self.lock:
            self.data[key] = val

    def save(self):
        with self.lock:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")
            os.replace(tmp, self.path)

CACHE = DiskCache(CACHE_FILE)
THREAD_LOCAL = threading.local()
SSL_CTX = ssl.create_default_context()

def get_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn is None:
        conn = http.client.HTTPSConnection("en.wikipedia.org", timeout=12, context=SSL_CTX)
        THREAD_LOCAL.conn = conn
    return conn

def reset_conn():
    conn = getattr(THREAD_LOCAL, "conn", None)
    if conn:
        try:
            conn.close()
        except Exception:
            pass
    THREAD_LOCAL.conn = None

def wiki_turbo_query(**params):
    params.update(format="json", formatversion="2")
    path = f"/w/api.php?{urllib.parse.urlencode(params)}"
    for attempt in range(3):
        try:
            conn = get_conn()
            conn.request("GET", path, headers={"User-Agent": USER_AGENT, "Connection": "keep-alive"})
            resp = conn.getresponse()
            raw = resp.read()
            if resp.status == 429:
                reset_conn()
                time.sleep(1.5 + attempt)
                continue
            if resp.status != 200:
                reset_conn()
                return {}
            return json.loads(raw.decode("utf-8"))
        except Exception:
            reset_conn()
            time.sleep(0.3 * (attempt + 1))
    return {}

def fetch_topic_lessons(subject, topic):
    cache_key = f"turbo::{subject}::{topic}"
    cached = CACHE.get(cache_key)
    if cached is not None:
        return cached

    query = topic if subject.lower() in topic.lower() else f"{topic} {subject}"
    want = tokens(topic)
    results = []
    seen = set()

    pg = wiki_turbo_query(
        action="query",
        generator="search",
        gsrsearch=query,
        gsrnamespace=0,
        gsrlimit=4,
        prop="extracts|info",
        explaintext=1,
        exchars=MAX_CHARS,
        inprop="url",
    )
    for p in pg.get("query", {}).get("pages", []):
        title = p.get("title", "")
        text = (p.get("extract") or "").strip()
        if not title or title in seen or len(text) < 400:
            continue
        if any(b in title.lower() for b in BAD_TITLE_SUBSTRINGS):
            continue
        if want and len(want & tokens(title + " " + text[:1000])) == 0:
            continue
        seen.add(title)
        cleaned = re.sub(r"\n{3,}", "\n\n", text)[:MAX_CHARS]
        results.append({
            "title": title,
            "content": cleaned,
            "source_url": p.get("fullurl", f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"),
            "licence": "CC BY-SA 4.0",
        })
        if len(results) >= LESSONS_PER_TOPIC:
            break

    CACHE.set(cache_key, results)
    return results

def load_existing_pool():
    pool = {}
    if not SRC_DIR.exists():
        return pool
    for jf in SRC_DIR.rglob("*.json"):
        try:
            data = json.loads(jf.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        code = data.get("subject_code")
        if code not in SUBJECTS:
            continue
        bucket = pool.setdefault(code, [])
        for m in data.get("modules", []):
            for l in m.get("lessons", []):
                title = l.get("title", "")
                if any(b in title.lower() for b in BAD_TITLE_SUBSTRINGS):
                    continue
                raw = l.get("content") or l.get("lesson_notes", "")
                if len(raw) >= 400:
                    bucket.append((tokens(title + " " + l.get("topic", "")), {
                        "title": title,
                        "content": raw[:MAX_CHARS],
                        "source_url": l.get("source_url", ""),
                        "licence": l.get("licence", "CC BY-SA"),
                    }))
    return pool

def format_outline(course_title, term, topic, title, raw_text):
    paras = [p.strip() for p in raw_text.split("\n\n") if len(p.strip()) > 40]
    summary = paras[-1][:450] if paras else raw_text[:450]
    return (
        f"## NERDC 2026 Curriculum Outline\n"
        f"- **Course:** {course_title}\n"
        f"- **Term:** {term}\n"
        f"- **Scheme Topic:** {topic}\n"
        f"- **Lesson Focus:** {title}\n\n"
        f"### Lesson Notes\n{raw_text}\n\n"
        f"### Key Summary\n{summary}"
    )

def clean_sentences(text):
    text = re.sub(r"==+[^=]+==+", " ", text)
    text = re.sub(r"\s+", " ", text)
    sents = re.split(r"(?<=[.!?])\s+", text)
    good = []
    banned = ("preface", "introduction", "this book", "chapter", "wikibooks", "wikipedia", "a-level", "gcse", "isbn")
    for s in sents:
        s = s.strip()
        if 55 <= len(s) <= 210 and not any(b in s.lower() for b in banned):
            if not s.endswith("?") and not re.match(r"^(See|Figure|Table|Note)\b", s):
                good.append(s)
    return good

def build_mcqs(lessons, topics, subject, count, used_q, seed_offset=0):
    rng = random.Random(f"{subject}-{seed_offset}")
    facts = []
    concept_defs = []
    for l in lessons:
        title = l["title"].split("/")[-1].strip()
        sents = clean_sentences(l.get("content", ""))
        for s in sents[:12]:
            facts.append((title, l.get("topic") or title, s, l.get("source_url", "")))
            m = re.match(r"^([A-Z][A-Za-z0-9\s\-]{2,40})\s+(?:is|are|refers to|means)\s+(.+)$", s)
            if m and len(m.group(2)) >= 35:
                concept_defs.append((m.group(1).strip(), m.group(2).strip(), l.get("source_url", "")))

    distractor_pool = list({t for t in topics if len(t) > 3} | {c[0] for c in concept_defs} | {f[0] for f in facts})
    if len(distractor_pool) < 6:
        distractor_pool += [f"{subject} Principle {i}" for i in range(1, 8)]

    questions = []
    rng.shuffle(concept_defs)
    for term, definition, url in concept_defs:
        if len(questions) >= count:
            break
        q_text = f"Which of the following best describes {term}?"
        if q_text in used_q:
            continue
        wrong_defs = [d for t, d, _ in concept_defs if t != term and d != definition]
        if len(wrong_defs) < 3:
            wrong_defs += [f[2] for f in facts if f[2] != definition]
        if len(wrong_defs) < 3:
            continue
        opts = [definition] + rng.sample(wrong_defs, 3)
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": definition, "source_url": url})

    rng.shuffle(facts)
    for title, topic_name, sent, url in facts:
        if len(questions) >= count:
            break
        q_text = f"In {subject}, which concept or topic is directly associated with the statement: \"{sent}\""
        if q_text in used_q:
            continue
        wrongs = [d for d in distractor_pool if d.lower() != topic_name.lower()]
        if len(wrongs) < 3:
            continue
        opts = [topic_name] + rng.sample(wrongs, 3)
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": topic_name, "source_url": url})

    idx = 1
    while len(questions) < count and topics:
        t = topics[(idx - 1) % len(topics)]
        q_text = f"Which of the following is an official NERDC curriculum focus area under {subject} (Topic Set {idx})?"
        idx += 1
        if q_text in used_q:
            continue
        wrongs = [w for w in distractor_pool if w != t]
        if len(wrongs) < 3:
            wrongs = ["Unrelated Topic A", "Unrelated Topic B", "Unrelated Topic C"]
        opts = [t] + rng.sample(wrongs, 3)
        rng.shuffle(opts)
        used_q.add(q_text)
        questions.append({"question": q_text, "options": opts, "answer": t, "source_url": ""})

    return questions[:count]

def get_all_nerdc_courses():
    courses = []
    for code, (name, jss_grp, ss_grp) in SUBJECTS.items():
        if jss_grp:
            for yr in (1, 2, 3):
                cls = f"JSS{yr}"
                courses.append({
                    "code": f"{code}-{cls}",
                    "id": f"{cls.lower()}-{slug(name)}",
                    "class": cls,
                    "subject": name,
                    "subject_code": code,
                    "group": jss_grp,
                    "file": f"{cls.lower()}/{slug(name)}.json",
                })
        if ss_grp:
            ss_name = SS_NAME_OVERRIDE.get(code, name)
            for yr in (1, 2, 3):
                cls = f"SS{yr}"
                courses.append({
                    "code": f"{code}-{cls}",
                    "id": f"{cls.lower()}-{slug(ss_name)}",
                    "class": cls,
                    "subject": ss_name,
                    "subject_code": code,
                    "group": ss_grp,
                    "file": f"{cls.lower()}/{slug(ss_name)}.json",
                })
    return courses

def main():
    parser = argparse.ArgumentParser(description="Ultra-fast NERDC 2026 course rebuilder.")
    parser.add_argument("--workers", type=int, default=20, help="Persistent HTTP workers (default: 20)")
    parser.add_argument("--only", nargs="+", help="Filter by course code prefix, e.g. HIS BIO ENG")
    parser.add_argument("--refresh", action="store_true", help="Overwrite existing files in output/nerdc_2026")
    args = parser.parse_args()

    t0 = time.time()
    all_courses = get_all_nerdc_courses()
    if args.only:
        prefixes = [p.upper() for p in args.only]
        all_courses = [c for c in all_courses if any(c["code"].startswith(p) for p in prefixes)]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "curriculum.json").write_text(json.dumps(all_courses, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Indexing local lessons from {SRC_DIR}...", flush=True)
    pool = load_existing_pool()

    needed_queries = set()
    for meta in all_courses:
        out_path = OUT_DIR / meta["file"]
        if out_path.exists() and not args.refresh:
            continue
        term_topics = NERDC_TOPICS.get(meta["code"]) or FALLBACK_TOPICS.get(meta["subject_code"]) or [["Core Concepts", "Applications", "Review"]] * 3
        existing = pool.get(meta["subject_code"], [])
        for topics in term_topics:
            for topic in topics:
                want = tokens(topic)
                hits = sum(1 for cand_toks, _ in existing if want and len(want & cand_toks) >= max(1, len(want) // 2))
                if hits < LESSONS_PER_TOPIC:
                    needed_queries.add((meta["subject"], topic))

    if needed_queries:
        print(f"Turbo-fetching {len(needed_queries)} unique NERDC topics with {args.workers} Keep-Alive workers...", flush=True)
        done_q = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(fetch_topic_lessons, subj, top) for subj, top in needed_queries]
            for fut in concurrent.futures.as_completed(futs):
                fut.result()
                done_q += 1
                if done_q % 100 == 0 or done_q == len(needed_queries):
                    print(f"  Topics fetched: {done_q}/{len(needed_queries)} ({time.time() - t0:.1f}s)", flush=True)
        CACHE.save()

    print(f"Assembling {len(all_courses)} course JSONs + MCQs...", flush=True)
    tot_migrated = 0
    tot_fetched = 0

    def assemble(meta):
        out_path = OUT_DIR / meta["file"]
        if out_path.exists() and not args.refresh:
            return 0, 0
        c_title = f"{meta['subject']} ({meta['class']})"
        term_topics = NERDC_TOPICS.get(meta["code"]) or FALLBACK_TOPICS.get(meta["subject_code"]) or [["Core Concepts", "Applications", "Review"]] * 3
        existing = pool.get(meta["subject_code"], [])
        used_titles = set()
        mig = 0
        fet = 0
        modules = []

        for m_idx, term in enumerate(TERMS):
            topics = term_topics[m_idx]
            m_title = ", ".join(topics[:3])
            lessons = []
            for topic in topics:
                want = tokens(topic)
                for cand_toks, cand in existing:
                    if cand["title"] in used_titles:
                        continue
                    if want and len(want & cand_toks) >= max(1, len(want) // 2):
                        used_titles.add(cand["title"])
                        lessons.append({
                            "course_title": c_title,
                            "module_title": m_title,
                            "topic": topic,
                            "title": cand["title"],
                            "lesson_notes": format_outline(c_title, term, topic, cand["title"], cand["content"]),
                            "content": cand["content"],
                            "source_url": cand["source_url"],
                            "licence": cand["licence"],
                        })
                        mig += 1
                        if sum(1 for x in lessons if x["topic"] == topic) >= LESSONS_PER_TOPIC:
                            break
                if sum(1 for x in lessons if x["topic"] == topic) < LESSONS_PER_TOPIC:
                    for page in fetch_topic_lessons(meta["subject"], topic):
                        if page["title"] in used_titles:
                            continue
                        used_titles.add(page["title"])
                        lessons.append({
                            "course_title": c_title,
                            "module_title": m_title,
                            "topic": topic,
                            "title": page["title"],
                            "lesson_notes": format_outline(c_title, term, topic, page["title"], page["content"]),
                            "content": page["content"],
                            "source_url": page["source_url"],
                            "licence": page["licence"],
                        })
                        fet += 1
                        if sum(1 for x in lessons if x["topic"] == topic) >= LESSONS_PER_TOPIC:
                            break
            modules.append({
                "number": m_idx + 1,
                "term": term,
                "title": m_title,
                "topics": topics,
                "lessons": lessons,
                "test": {"questions": []},
            })

        used_q = set()
        for m in modules:
            m["test"]["questions"] = build_mcqs(m["lessons"], m["topics"], meta["subject"], TEST_Q_COUNT, used_q, m["number"])
        all_lessons = [l for m in modules for l in m["lessons"]]
        all_topics = [t for m in modules for t in m["topics"]]
        final_qs = build_mcqs(all_lessons, all_topics, meta["subject"], EXAM_Q_COUNT, used_q, 99)

        course_obj = {
            "code": meta["code"],
            "id": meta["id"],
            "class": meta["class"],
            "subject": meta["subject"],
            "subject_code": meta["subject_code"],
            "group": meta["group"],
            "course_title": c_title,
            "status": "ready",
            "modules": modules,
            "final_exam": {"questions": final_qs},
        }
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(course_obj, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, out_path)
        return mig, fet

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for mig, fet in ex.map(assemble, all_courses):
            tot_migrated += mig
            tot_fetched += fet

    print(f"\nDONE! Built {len(all_courses)} NERDC 2026 courses in {time.time() - t0:.1f}s! (Migrated: {tot_migrated}, Fetched: {tot_fetched})")

if __name__ == "__main__":
    main()
