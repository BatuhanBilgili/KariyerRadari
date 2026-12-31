// Belgelerde kullanılan küçük Markdown alt kümesi: # başlıklar, - maddeler, **kalın**.
// Hem ekranda hem PDF'te aynı bloklar kullanılır; metin hiçbir zaman HTML olarak işlenmez.

export type Block =
  | { type: "heading"; level: 1 | 2 | 3; text: string }
  | { type: "list"; items: string[] }
  | { type: "paragraph"; text: string };

export function parseMarkdown(source: string): Block[] {
  const blocks: Block[] = [];
  let open = false; // Son bloğa satır eklenebilir mi
  for (const raw of source.split("\n")) {
    const line = raw.trim();
    const last = blocks.at(-1);
    const heading = /^(#{1,6})\s+(.+)$/.exec(line);
    const item = /^[-*•]\s+(.+)$/.exec(line);
    if (!line || /^-{3,}$/.test(line)) {
      open = false;
    } else if (heading) {
      blocks.push({
        type: "heading",
        level: Math.min(heading[1].length, 3) as 1 | 2 | 3,
        text: heading[2].replace(/\*\*/g, ""),
      });
      open = false;
    } else if (item) {
      if (last?.type === "list") last.items.push(item[1]);
      else blocks.push({ type: "list", items: [item[1]] });
      open = false;
    } else if (open && last?.type === "paragraph") {
      last.text += `\n${line}`;
    } else {
      blocks.push({ type: "paragraph", text: line });
      open = true;
    }
  }
  return blocks;
}

/** **kalın** işaretlerini parçalara ayırır; tekli yıldız ve ters tırnakları temizler. */
export function parseInline(text: string): { text: string; bold: boolean }[] {
  return text
    .split(/(\*\*[^*]+\*\*)/)
    .filter(Boolean)
    .map((part) => {
      const bold = part.startsWith("**") && part.endsWith("**");
      return { text: (bold ? part.slice(2, -2) : part).replace(/[*`]/g, ""), bold };
    });
}
