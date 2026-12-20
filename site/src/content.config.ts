import { glob } from "astro/loaders";
import { defineCollection, z } from "astro:content";

const cases = defineCollection({
  loader: glob({
    base: "../cases",
    pattern: "*/case_page.md",
    generateId: ({ entry }) => entry.split("/")[0],
  }),
  schema: z.object({
    case_number: z.number(),
    title: z.string(),
    one_line_pain: z.string(),
  }),
});

export const collections = { cases };
