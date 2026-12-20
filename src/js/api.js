"use strict";

/* API
   Talks to the FastAPI server using axios (from the slides).
   Every function returns { ok: true, data } or { ok: false, error, status }. */

const API = (function () {

	const TOKEN_KEY = "alawabalo_token";
	const TOPICS = ["General", "Privacy", "Tech", "Art", "Music", "Life", "Questions"];

	/* Page opened from the FastAPI server (port 8000): use the same address.
	   Opened from somewhere else (like Live Server): call the server on port 8000. */
	const BASE = location.port === "8000" ? "" : "http://127.0.0.1:8000";

	const http = axios.create({ baseURL: BASE + "/api" });

	/* The token is kept in sessionStorage, so the login ends when the tab closes. */
	function getToken() { return sessionStorage.getItem(TOKEN_KEY); }
	function clearToken() { sessionStorage.removeItem(TOKEN_KEY); }

	/* Before every request, add the header   Authorization: Bearer <token>   */
	http.interceptors.request.use(function (config) {
		const token = getToken();
		if (token) config.headers.Authorization = "Bearer " + token;
		return config;
	});

	function errorText(err) {
		if (!err.response) return "Cannot reach the server. Is it running?";
		const status = err.response.status;
		const detail = err.response.data && err.response.data.detail;
		if (status === 429) return "Too many tries. Please wait a minute.";
		if (status === 422 && Array.isArray(detail)) {
			return detail.map(d => d.loc[d.loc.length - 1] + ": " + d.msg).join(" ");
		}
		return typeof detail === "string" ? detail : "Something went wrong (" + status + ").";
	}

	async function call(request) {
		try {
			const res = await request;
			return { ok: true, data: res.data };
		} catch (err) {
			return { ok: false, status: err.response ? err.response.status : 0, error: errorText(err) };
		}
	}

	/* Register and login both give back a token. We keep it. */
	async function getToken_from(request) {
		const res = await call(request);
		if (res.ok) sessionStorage.setItem(TOKEN_KEY, res.data.access_token);
		return res;
	}

	return {
		TOPICS: TOPICS,
		hasToken: () => !!getToken(),
		clearToken: clearToken,

		/* auth */
		register: (username, password, displayName) =>
			getToken_from(http.post("/auth/register", { username: username, password: password, display_name: displayName })),
		login: (username, password) =>
			getToken_from(http.post("/auth/login", { username: username, password: password })),
		logout: async function () { await call(http.post("/auth/logout")); clearToken(); },
		me: () => call(http.get("/auth/me")),

		/* users */
		getProfile: (username) => call(http.get("/users/" + encodeURIComponent(username))),
		updateProfile: (changes) => call(http.put("/users/me", changes)),
		deleteAccount: async function () {
			const res = await call(http.delete("/users/me"));
			if (res.ok) clearToken();
			return res;
		},

		/* posts */
		getPosts: (topic) => call(http.get("/posts", { params: topic && topic !== "all" ? { topic: topic } : {} })),
		getPost: (id) => call(http.get("/posts/" + encodeURIComponent(id))),
		addPost: (topic, title, body, audience) =>
			call(http.post("/posts", { topic: topic, title: title, body: body, audience: audience })),
		deletePost: (id) => call(http.delete("/posts/" + id)),
		vote: (id, value) => call(http.post("/posts/" + id + "/vote", { value: value })),

		/* comments */
		getComments: (postId) => call(http.get("/posts/" + encodeURIComponent(postId) + "/comments")),
		addComment: (postId, text) => call(http.post("/posts/" + postId + "/comments", { text: text })),
		deleteComment: (id) => call(http.delete("/comments/" + id))
	};
})();
