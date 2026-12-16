/** A Cursor model slug such as `claude-opus-5-5-xhigh-fast`: the model id, then its effort, then an optional `-fast` tier. */
export function parseCursorModel(slug: string): { model: string; thinking?: string } {
	const match = /^(.+?)-(low|medium|high|xhigh|max)(?:-fast)?$/.exec(slug);
	return match ? { model: match[1]!, thinking: match[2]! } : { model: slug.replace(/-fast$/, "") };
}

/**
 * The Pi model for a `model` value a pstack skill passes. A Cursor slug, with or without a `provider/` prefix, becomes
 * `<id>:<effort>` when Pi knows the id and not the slug. Anything else, a Pi id or a `:<level>` suffix included, passes through.
 */
export function piModel(value: string, known: (provider: string | undefined, id: string) => boolean): string {
	if (value.includes(":")) return value;
	const slash = value.indexOf("/");
	const provider = slash === -1 ? undefined : value.slice(0, slash);
	const slug = value.slice(slash + 1);
	if (known(provider, slug)) return value;
	const { model, thinking } = parseCursorModel(slug);
	if (model === slug || !known(provider, model)) return value;
	return `${provider === undefined ? "" : `${provider}/`}${model}${thinking ? `:${thinking}` : ""}`;
}
