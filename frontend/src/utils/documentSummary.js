function plural(count, word) {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

export function describeDocument(document) {
  const unit = document.file_type === "pptx" ? "slide" : "page";
  const pages = plural(document.page_count || 0, unit);
  const sections = plural(document.sections.length, "section");
  return `${document.title} is open. ${pages}, ${sections}.`;
}
