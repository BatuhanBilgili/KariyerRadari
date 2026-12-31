import { parseInline, parseMarkdown } from "@/lib/markdown";

function Inline({ text }: { text: string }) {
  return parseInline(text).map((part, i) => (part.bold ? <strong key={i}>{part.text}</strong> : part.text));
}

/** Hazırlanan CV veya ön yazıyı kağıt görünümünde gösterir. */
export default function Document({ markdown }: { markdown: string }) {
  return (
    <div className="document">
      {parseMarkdown(markdown).map((block, i) => {
        if (block.type === "list") {
          return <ul key={i}>{block.items.map((item, j) => <li key={j}><Inline text={item} /></li>)}</ul>;
        }
        if (block.type === "paragraph") return <p key={i}><Inline text={block.text} /></p>;
        const Heading = (["h2", "h3", "h4"] as const)[block.level - 1];
        return <Heading key={i} className={`doc-h${block.level}`}>{block.text}</Heading>;
      })}
    </div>
  );
}
