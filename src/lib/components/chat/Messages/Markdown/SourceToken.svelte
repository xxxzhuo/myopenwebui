<script lang="ts">
	import { LinkPreview } from 'bits-ui';
	import { decodeString } from '$lib/utils';
	import Source from './Source.svelte';

	export let id;
	export let token;
	export let sourceIds = [];
	export let onClick: Function = () => {};

	let containerElement;
	let openPreview = false;

	const isValidSourceTitle = (value: string | null | undefined) => {
		if (typeof value !== 'string') return false;
		const normalized = value.trim();
		if (!normalized) return false;
		const lowered = normalized.toLowerCase();
		return lowered !== 'undefined' && lowered !== 'null' && lowered !== 'n/a';
	};

	// Helper function to return only the domain from a URL
	function getDomain(url: string): string {
		const domain = url.replace('http://', '').replace('https://', '').split(/[/?#]/)[0];

		if (domain.startsWith('www.')) {
			return domain.slice(4);
		}
		return domain;
	}

	// Helper function to check if text is a URL and return the domain
	function formattedTitle(title: string): string {
		if (title.startsWith('http')) {
			return getDomain(title);
		}

		return title;
	}

	const getDisplayTitle = (title: string) => {
		if (!isValidSourceTitle(title)) return '';
		if (title.length > 30) {
			return title.slice(0, 15) + '...' + title.slice(-10);
		}
		return title;
	};

	const getResolvedTitle = (index: number) => {
		const value = sourceIds[index];
		return isValidSourceTitle(value) ? value.trim() : null;
	};

	const getValidIdentifiers = () => {
		const identifiers = token.citationIdentifiers ?? token.ids ?? [];
		return identifiers.filter((identifier) => {
			const index =
				typeof identifier === 'string' ? parseInt(identifier.split('#')[0]) - 1 : identifier - 1;
			return index >= 0 && isValidSourceTitle(sourceIds[index]);
		});
	};
</script>

{#if sourceIds}
	{@const validIdentifiers = getValidIdentifiers()}
	{#if validIdentifiers.length === 1}
		{@const identifier = validIdentifiers[0]}
		{@const sourceIndex =
			typeof identifier === 'string' ? parseInt(identifier.split('#')[0]) - 1 : identifier - 1}
		<Source id={identifier} title={getResolvedTitle(sourceIndex)} {onClick} />
	{:else if validIdentifiers.length > 1}
		{@const firstIdentifier = validIdentifiers[0]}
		{@const firstIndex =
			typeof firstIdentifier === 'string'
				? parseInt(firstIdentifier.split('#')[0]) - 1
				: firstIdentifier - 1}
		{@const firstTitle = getResolvedTitle(firstIndex)}
		{#if firstTitle}
			<LinkPreview.Root openDelay={0} bind:open={openPreview}>
				<LinkPreview.Trigger>
					<button
						aria-label={`${getDisplayTitle(formattedTitle(decodeString(firstTitle)))} +${validIdentifiers.length - 1} more sources`}
						class="text-[10px] w-fit translate-y-[2px] px-2 py-0.5 dark:bg-white/5 dark:text-white/80 dark:hover:text-white bg-gray-50 text-black/80 hover:text-black transition rounded-xl"
						on:click={() => {
							openPreview = !openPreview;
						}}
					>
						<span class="line-clamp-1">
							{getDisplayTitle(formattedTitle(decodeString(firstTitle)))}
							<span class="dark:text-white/50 text-black/50"
								>+{validIdentifiers.length - 1}</span
							>
						</span>
					</button>
				</LinkPreview.Trigger>
				<LinkPreview.Content
					class="z-[999]"
					align="start"
					strategy="fixed"
					sideOffset={6}
					el={containerElement}
				>
					<div class="bg-gray-50 dark:bg-gray-850 rounded-xl p-1 cursor-pointer">
						{#each validIdentifiers as identifier}
							{@const id =
								typeof identifier === 'string' ? parseInt(identifier.split('#')[0]) : identifier}
							<div class="">
								<Source id={identifier} title={getResolvedTitle(id - 1)} {onClick} />
							</div>
						{/each}
					</div>
				</LinkPreview.Content>
			</LinkPreview.Root>
		{/if}
	{/if}
{/if}
