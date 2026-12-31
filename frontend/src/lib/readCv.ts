import { loadScript } from "./loadScript";

const PDFJS = "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.4.120";

interface PdfPage {
  getTextContent(): Promise<{ items: { str?: string; hasEOL?: boolean }[] }>;
}
interface PdfJs {
  GlobalWorkerOptions: { workerSrc: string };
  getDocument(options: { data: Uint8Array; isEvalSupported: boolean }): {
    promise: Promise<{ numPages: number; getPage(n: number): Promise<PdfPage> }>;
  };
}

/** Yüklenen CV dosyasını metne çevirir. Okunamazsa kullanıcıya gösterilecek bir hata fırlatır. */
export async function readCvFile(file: File): Promise<string> {
  if (/\.(txt|md)$/i.test(file.name)) return (await file.text()).trim();
  if (!/\.pdf$/i.test(file.name)) {
    throw new Error("Yalnızca PDF, TXT ve MD dosyaları okunabiliyor. CV metnini kutuya yapıştırabilirsin.");
  }

  let text = "";
  try {
    await loadScript(
      `${PDFJS}/pdf.min.js`,
      "sha512-ml/QKfG3+Yes6TwOzQb7aCNtJF4PUyha6R3w8pSTo/VJSywl7ZreYvvtUso7fKevpsI+pYVVwnu82YO0q3V6eg=="
    );
    const pdfjs = (window as unknown as { pdfjsLib: PdfJs }).pdfjsLib;
    pdfjs.GlobalWorkerOptions.workerSrc = `${PDFJS}/pdf.worker.min.js`;
    const pdf = await pdfjs.getDocument({
      data: new Uint8Array(await file.arrayBuffer()),
      // Zararlı bir PDF'in sayfada kod çalıştırmasını önler (CVE-2024-4367)
      isEvalSupported: false,
    }).promise;
    for (let i = 1; i <= pdf.numPages; i++) {
      const { items } = await (await pdf.getPage(i)).getTextContent();
      text += items.map((item) => (item.str ?? "") + (item.hasEOL ? "\n" : "")).join("") + "\n";
    }
  } catch {
    throw new Error("PDF okunamadı. CV metnini kopyalayıp kutuya yapıştırabilirsin.");
  }
  text = text.replace(/[ \t]+/g, " ").replace(/ ?\n ?/g, "\n").trim();
  if (!text) {
    throw new Error("Bu PDF'te seçilebilir metin yok, büyük ihtimalle taranmış bir görüntü. CV metnini kutuya yapıştır.");
  }
  return text;
}
