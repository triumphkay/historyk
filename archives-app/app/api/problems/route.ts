import sqlite3 from "sqlite3";
import path from "path";
import { NextResponse } from "next/server";

type SessionRow = {
  id: string;
  session: string;
  number: number;
  form: string;
  question: string;
  type: string;
  timeline: string | null;
  statements: string | null;
  passage: string;
  passage_emphasize: string | null;
  passage_analyze: string;
  passage_result: string;
  options: string;
  analyze: string;
  option_emphasize: string | null;
  option_analyze: string;
  option_result: string;
  answer: number;
  actual_answer: string | null;
};

function parseJsonArray(raw: string | null): string[] {
  if (!raw) return [];
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.map((item) => String(item)) : [];
  } catch {
    return [];
  }
}

function parseAnswer(raw: number | string): number {
  const parsed = Number(raw);
  return Number.isInteger(parsed) && parsed >= 0 && parsed <= 5 ? parsed : 0;
}

export async function GET() {
  const dbPath = path.resolve(
    process.cwd(),
    "../data-pipeline/database/korean-history.db",
  );

  return new Promise<Response>((resolve) => {
    const db = new sqlite3.Database(dbPath, sqlite3.OPEN_READONLY, (err) => {
      if (err) {
        resolve(
          NextResponse.json(
            { error: "Failed to connect to database" },
            { status: 500 },
          ),
        );
      }
    });

    db.all(
      `
      SELECT id, session, number, form, question, type, timeline, statements, passage, passage_emphasize, passage_analyze, passage_result, options, analyze, option_emphasize, option_analyze, option_result, answer, actual_answer
      FROM sessions
      ORDER BY CAST(session AS INTEGER), number
      `,
      [],
      (err, rows: SessionRow[]) => {
        if (err) {
          resolve(
            NextResponse.json({ error: err.message }, { status: 500 }),
          );
          db.close();
          return;
        }

        const parsedRows = rows.map((row) => ({
          id: row.id,
          session: row.session,
          number: row.number,
          form: row.form,
          question: row.question,
          type: row.type,
          timeline: parseJsonArray(row.timeline),
          statements: parseJsonArray(row.statements),
          passage: parseJsonArray(row.passage),
          passageEmphasize: parseJsonArray(row.passage_emphasize),
          passageAnalyze: parseJsonArray(row.passage_analyze),
          passageResult: parseJsonArray(row.passage_result),
          options: parseJsonArray(row.options),
          analyze: parseJsonArray(row.analyze),
          optionEmphasize: parseJsonArray(row.option_emphasize),
          optionAnalyze: parseJsonArray(row.option_analyze),
          optionResult: parseJsonArray(row.option_result),
          answer: parseAnswer(row.answer),
          actualAnswer: parseJsonArray(row.actual_answer),
        }));

        resolve(NextResponse.json(parsedRows));
        db.close();
      },
    );
  });
}
