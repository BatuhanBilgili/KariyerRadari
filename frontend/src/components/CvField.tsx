"use client";

import { useState, type ChangeEvent } from "react";
import { readCvFile } from "@/lib/readCv";

/** CV metni: dosyadan okunur veya elle yazılır. */
export default function CvField({ value, onChange }: { value: string; onChange: (text: string) => void }) {
  const [error, setError] = useState("");
  const [reading, setReading] = useState(false);

  const handleFile = async (e: ChangeEvent<HTMLInputElement>) => {
    const input = e.target;
    const file = input.files?.[0];
    if (!file) return;
    setError("");
    setReading(true);
    try {
      onChange(await readCvFile(file));
    } catch (err) {
      setError((err as Error).message);
    }
    setReading(false);
    input.value = "";
  };

  return (
    <>
      <div className="field">
        <label htmlFor="cv-file">CV dosyan (PDF, TXT veya MD)</label>
        <input id="cv-file" type="file" accept=".pdf,.txt,.md" onChange={handleFile} />
        {reading && <p className="hint" role="status">Dosya okunuyor…</p>}
        {error && <p className="notice error" role="alert">{error}</p>}
      </div>
      <div className="field">
        <label htmlFor="cv-text">CV metnin</label>
        <p className="hint">Dosyadan okunan metin burada görünür. Eksik veya karışık yer varsa düzelt.</p>
        <textarea id="cv-text" value={value} onChange={(e) => onChange(e.target.value)} />
      </div>
    </>
  );
}
