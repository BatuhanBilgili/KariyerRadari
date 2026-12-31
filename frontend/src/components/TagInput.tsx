"use client";

import { useState } from "react";

interface Props {
  id: string;
  label: string;
  hint?: string;
  values: string[];
  suggestions: string[];
  /** Yazarken önerilen adlar. "aydin" yazılınca listedeki "Aydın" eklenir. */
  options?: string[];
  onChange: (values: string[]) => void;
}

/** "Iğdır", "IĞDIR" ve "igdir" aynı olsun */
const simplify = (text: string) =>
  text.toLocaleLowerCase("tr").replaceAll("ı", "i").normalize("NFKD").replace(/\p{M}/gu, "");

/** Enter veya virgülle eklenen kelime listesi. */
export default function TagInput({ id, label, hint, values, suggestions, options = [], onChange }: Props) {
  const [text, setText] = useState("");
  const add = (value: string) => {
    const added = value
      .split(",")
      .map((v) => v.trim())
      .map((v) => options.find((o) => simplify(o) === simplify(v)) ?? v)
      .filter((v) => v && !values.includes(v));
    if (added.length) onChange([...values, ...new Set(added)]);
    setText("");
  };
  const unused = suggestions.filter((s) => !values.includes(s)).slice(0, 6);

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      {hint && <p className="hint" id={`${id}-hint`}>{hint}</p>}
      {values.length > 0 && (
        <ul className="tags">
          {values.map((value) => (
            <li key={value}>
              {value}
              <button type="button" aria-label={`${value} kaldır`} onClick={() => onChange(values.filter((v) => v !== value))}>
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
      <div className="input-row">
        <input
          id={id}
          type="text"
          list={options.length ? `${id}-options` : undefined}
          autoComplete="off"
          value={text}
          aria-describedby={hint ? `${id}-hint` : undefined}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" || e.key === ",") {
              e.preventDefault();
              add(text);
            }
          }}
          // Yazılıp Enter'a basılmadan kaydedilen kelime kaybolmasın
          onBlur={() => add(text)}
        />
        {options.length > 0 && (
          <datalist id={`${id}-options`}>
            {options.filter((o) => !values.includes(o)).map((o) => <option key={o} value={o} />)}
          </datalist>
        )}
        <button type="button" className="button secondary" onClick={() => add(text)}>Ekle</button>
      </div>
      {unused.length > 0 && (
        <p className="suggestions">
          Öneriler:{" "}
          {unused.map((s) => (
            // preventDefault: yarım yazılmış kelime, odak kaybolduğu için eklenmesin
            <button key={s} type="button" className="link" onMouseDown={(e) => e.preventDefault()} onClick={() => add(s)}>
              {s}
            </button>
          ))}
        </p>
      )}
    </div>
  );
}
