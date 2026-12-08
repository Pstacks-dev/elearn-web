"use client";

import { useEffect, useState, type FormEvent } from "react";
import type { QuestionItem } from "@/lib/course-index";
import { cleanThirdPartyReferences } from "@/lib/course-display";
import styles from "./quiz-player.module.css";

type Props = {
  id: string;
  title: string;
  questions: QuestionItem[];
  timeLimitMinutes: number;
};

function cleanQuestionText(value: string) {
  return cleanThirdPartyReferences(value)
    .replace(/\bocr\b/gi, "")
    .replace(/\$\$/g, "")
    .replace(/[ \t]{2,}/g, " ")
    .replace(/\[([^\]]+)\]\(https?:\/\/[^)]+\)/gi, "$1")
    .replace(/https?:\/\/\S+/gi, "")
    .trim();
}

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const remainder = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remainder).padStart(2, "0")}`;
}

export default function QuizPlayer({ id, title, questions, timeLimitMinutes }: Props) {
  const [started, setStarted] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [remainingSeconds, setRemainingSeconds] = useState(timeLimitMinutes * 60);
  const [selectedOptions, setSelectedOptions] = useState<Record<number, string>>({});
  const [responses, setResponses] = useState<Record<number, string>>({});

  useEffect(() => {
    if (!started || submitted) return;
    const timer = window.setInterval(() => {
      setRemainingSeconds((current) => Math.max(current - 1, 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [started, submitted]);

  useEffect(() => {
    if (started && remainingSeconds === 0) setSubmitted(true);
  }, [started, remainingSeconds]);

  const attemptedCount = questions.reduce((count, item, index) => {
    const attempted = item.options?.length
      ? selectedOptions[index] !== undefined
      : Boolean(responses[index]?.trim());
    return count + Number(attempted);
  }, 0);
  const gradableQuestions = questions.reduce(
    (count, item) => count + Number(Boolean(item.options?.includes(item.answer ?? ""))),
    0,
  );
  const correctCount = questions.reduce(
    (count, item, index) =>
      count + Number(
        Boolean(item.options?.includes(item.answer ?? "")) &&
          selectedOptions[index] === item.answer,
      ),
    0,
  );
  const scorePercentage = gradableQuestions
    ? Math.round((correctCount / gradableQuestions) * 100)
    : 0;
  const progress = questions.length ? (attemptedCount / questions.length) * 100 : 0;

  function submitAssessment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSubmitted(true);
  }

  return (
    <section id={id} className={styles.player} aria-label={title}>
      <header className={styles.heading}>
        <div>
          <p>ASSESSMENT</p>
          <h2>{title}</h2>
        </div>
        {questions.length > 0 && (
          <span className={styles.questionCount}>
            {questions.length} questions
          </span>
        )}
      </header>

      {questions.length === 0 ? (
        <p className={styles.empty}>Questions for this assessment are being prepared.</p>
      ) : !started ? (
        <div className={styles.intro}>
          <p>
            This assessment has {questions.length} questions and a
            {" "}{timeLimitMinutes}-minute time limit.
          </p>
          <button type="button" className={styles.primaryButton} onClick={() => setStarted(true)}>
            Start assessment
          </button>
        </div>
      ) : (
        <>
          <div className={styles.statusBar}>
            <div className={styles.progressCopy}>
              <span>{submitted ? "Assessment submitted" : `${attemptedCount} of ${questions.length} answered`}</span>
              <span className={remainingSeconds < 300 && !submitted ? styles.warning : undefined}>
                {submitted ? "Time stopped" : `Time remaining ${formatTime(remainingSeconds)}`}
              </span>
            </div>
            <div
              className={styles.progressTrack}
              role="progressbar"
              aria-label="Assessment completion"
              aria-valuemin={0}
              aria-valuemax={questions.length}
              aria-valuenow={attemptedCount}
            >
              <span style={{ width: `${progress}%` }} />
            </div>
          </div>

          {submitted && (
            <p className={styles.result} role="status">
              {gradableQuestions > 0
                ? `Score: ${correctCount}/${gradableQuestions} (${scorePercentage}%).${gradableQuestions < questions.length ? ` ${questions.length - gradableQuestions} written-response questions need manual review.` : ""}`
                : "Submitted · Review the supplied answers below; these questions do not include answer choices for automatic grading."}
            </p>
          )}

          <form onSubmit={submitAssessment}>
            <ol className={styles.questions}>
              {questions.map((item, index) => {
                const hasAnswer = typeof item.answer === "string" && item.answer.trim().length > 0;
                const options = item.options ?? [];
                const isGradable = options.includes(item.answer ?? "");
                const isCorrect = selectedOptions[index] === item.answer;
                return (
                  <li key={`${index}-${item.question}`} className={styles.question}>
                    <div className={styles.questionNumber}>QUESTION {String(index + 1).padStart(2, "0")}</div>
                    <p className={styles.prompt}>{cleanQuestionText(item.question)}</p>
                    {options.length > 0 ? (
                      <fieldset className={styles.options} disabled={submitted}>
                        <legend className={styles.srOnly}>Choose an answer</legend>
                        {options.map((option, optionIndex) => (
                          <label
                            className={[
                              styles.option,
                              submitted && isGradable && option === item.answer ? styles.correctOption : "",
                              submitted && isGradable && selectedOptions[index] === option && !isCorrect
                                ? styles.incorrectOption
                                : "",
                            ].filter(Boolean).join(" ")}
                            key={`${optionIndex}-${option}`}
                          >
                            <input
                              type="radio"
                              name={`question-${index}`}
                              value={option}
                              checked={selectedOptions[index] === option}
                              onChange={() => setSelectedOptions((current) => ({
                                ...current,
                                [index]: option,
                              }))}
                            />
                            <span className={styles.optionLetter}>
                              {String.fromCharCode(65 + optionIndex)}
                            </span>
                            <span>{cleanQuestionText(option)}</span>
                          </label>
                        ))}
                      </fieldset>
                    ) : (
                      <label className={styles.responseLabel}>
                        <span>Your answer</span>
                        <textarea
                          rows={3}
                          value={responses[index] ?? ""}
                          disabled={submitted}
                          onChange={(event) => setResponses((current) => ({
                            ...current,
                            [index]: event.target.value,
                          }))}
                          placeholder="Write your answer here"
                        />
                      </label>
                    )}
                    {submitted && hasAnswer && (
                      <p className={styles.answer}>
                        <strong>{isGradable ? (isCorrect ? "Correct answer" : "Answer") : "Suggested answer"}:</strong>
                        {" "}{cleanQuestionText(item.answer ?? "")}
                        {item.explanation ? ` ${cleanQuestionText(item.explanation)}` : ""}
                      </p>
                    )}
                    {submitted && isGradable && selectedOptions[index] !== undefined && (
                      <p className={isCorrect ? styles.correct : styles.incorrect}>
                        {isCorrect ? "Your answer is correct." : "Your answer is incorrect."}
                      </p>
                    )}
                  </li>
                );
              })}
            </ol>
            {!submitted && (
              <div className={styles.footer}>
                <p>{questions.length - attemptedCount} unanswered</p>
                <button type="submit" className={styles.primaryButton}>Submit assessment</button>
              </div>
            )}
          </form>
        </>
      )}
    </section>
  );
}
