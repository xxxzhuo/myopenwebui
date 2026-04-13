import { WEBUI_API_BASE_URL } from '$lib/constants';

export const xiansouChat = async (
	token: string,
	body: {
		messages: Array<{ role: string; content: string }>;
		chat_id?: string | null;
		mode?: string;
		retrieval_filters?: Record<string, unknown> | null;
	}
) => {
	let error = null;

	const res = await fetch(`${WEBUI_API_BASE_URL}/xiansou/chat`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			'Content-Type': 'application/json',
			...(token && { authorization: `Bearer ${token}` })
		},
		body: JSON.stringify(body)
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err?.detail ?? err?.message ?? '先搜 AI 请求失败';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

export const xiansouUpload = async (
	token: string,
	file: File,
	metadata?: {
		brand?: string;
		product_type?: string;
		source?: string;
		version?: string;
	} | null
) => {
	const data = new FormData();
	data.append('file', file);

	if (metadata?.brand) data.append('brand', metadata.brand);
	if (metadata?.product_type) data.append('product_type', metadata.product_type);
	if (metadata?.source) data.append('source', metadata.source);
	if (metadata?.version) data.append('version', metadata.version);

	let error = null;
	const res = await fetch(`${WEBUI_API_BASE_URL}/xiansou/upload`, {
		method: 'POST',
		headers: {
			Accept: 'application/json',
			...(token && { authorization: `Bearer ${token}` })
		},
		body: data
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err?.detail ?? err?.message ?? '先搜 AI 上传失败';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};

export const getXiansouTaskStatus = async (token: string, taskId: string) => {
	let error = null;
	const res = await fetch(`${WEBUI_API_BASE_URL}/xiansou/tasks/${taskId}`, {
		method: 'GET',
		headers: {
			Accept: 'application/json',
			...(token && { authorization: `Bearer ${token}` })
		}
	})
		.then(async (res) => {
			if (!res.ok) throw await res.json();
			return res.json();
		})
		.catch((err) => {
			error = err?.detail ?? err?.message ?? '先搜 AI 任务状态查询失败';
			console.error(err);
			return null;
		});

	if (error) {
		throw error;
	}

	return res;
};
