import { parseInline, parseMarkdown } from "./markdown";

const inline = (text: string) => parseInline(text).map(({ text, bold }) => ({ text, bold }));

/**
 * Metni seçilebilir bir A4 PDF indirir. Eskiden sayfanın görüntüsü alınıyordu;
 * başvuru sistemleri görüntüdeki yazıyı okuyamaz.
 */
export async function downloadPdf(markdown: string, fileName: string): Promise<void> {
  const [{ default: pdfMake }, { default: fonts }] = await Promise.all([
    import("pdfmake/build/pdfmake"),
    import("pdfmake/build/vfs_fonts"),
  ]);
  pdfMake.addVirtualFileSystem(fonts);

  const content = parseMarkdown(markdown).map((block) => {
    if (block.type === "heading") {
      return { text: block.text, style: `h${block.level}`, headlineLevel: block.level };
    }
    if (block.type === "list") {
      return { ul: block.items.map((item) => ({ text: inline(item) })), margin: [0, 2, 0, 6] };
    }
    return { text: inline(block.text), margin: [0, 0, 0, 6] };
  });

  await pdfMake
    .createPdf({
      pageSize: "A4",
      pageMargins: [48, 44, 48, 44],
      content,
      defaultStyle: { fontSize: 10, lineHeight: 1.25, color: "#161616" },
      styles: {
        h1: { fontSize: 20, bold: true, margin: [0, 0, 0, 4] },
        h2: { fontSize: 12.5, bold: true, margin: [0, 10, 0, 4] },
        h3: { fontSize: 10.5, bold: true, margin: [0, 5, 0, 2] },
      },
      // Başlık sayfanın sonunda tek başına kalmasın
      pageBreakBefore: (
        node: { headlineLevel?: number },
        nodes: { getFollowingNodesOnPage(): unknown[] }
      ) => Boolean(node.headlineLevel) && nodes.getFollowingNodesOnPage().length === 0,
    })
    .download(fileName);
}
