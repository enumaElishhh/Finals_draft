"use strict";

(async function () {

	const body = document.body;
	const PAGE = body.dataset.page;
	const AUTH = body.dataset.auth || "any";
	const ROOT = body.dataset.root || "";

	if (typeof API === "undefined") {
		const warn = document.createElement("p");
		warn.style.cssText = "background:#ffe3dc;border:1px solid #b22222;padding:10px;margin:0;";
		warn.textContent = "api.js or axios did not load. Check your internet connection and the script paths.";
		document.body.prepend(warn);
		return;
	}

	/* WHO IS LOGGED IN? Ask the server (GET /api/auth/me). */
	let user = null;
	if (API.hasToken()) {
		const res = await API.me();
		if (res.ok) user = res.data;
		else API.clearToken();
	}

	if (AUTH === "required" && !user) { location.replace(ROOT + "pages/login.html"); return; }
	if (AUTH === "guest" && user) { location.replace(ROOT + "pages/feed.html"); return; }

	const $ = (sel) => document.querySelector(sel);

	function el(tag, props, ...kids) {
		const n = document.createElement(tag);
		for (const [k, v] of Object.entries(props || {})) {
			if (k === "class") n.className = v;
			else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
			else n.setAttribute(k, v);
		}
		kids.flat().forEach(c => {
			if (c === null || c === undefined || c === false) return;
			n.append(c.nodeType ? c : document.createTextNode(c));
		});
		return n;
	}

	function showMessage(text, type) {
		const box = $("#message");
		if (!box) { alert(text); return; }
		box.textContent = text;
		box.className = "message " + type;
		box.hidden = false;
	}

	/* Shows the server's error. Returns true if the request failed. */
	function failed(res) {
		if (res.ok) return false;
		if (res.status === 401 && user) { API.clearToken(); location.href = ROOT + "pages/login.html"; return true; }
		showMessage(res.error, "error");
		return true;
	}

	function timeAgo(ts) {
		const s = Math.floor((Date.now() - ts) / 1000);
		if (s < 60) return "just now";
		if (s < 3600) return Math.floor(s / 60) + " min ago";
		if (s < 86400) return Math.floor(s / 3600) + " h ago";
		return Math.floor(s / 86400) + " d ago";
	}

	function fillSelect(select, options) {
		select.replaceChildren(...options.map(o => el("option", { value: o.value }, o.label)));
	}

	function authorLink(username) {
		return el("a", { href: ROOT + "pages/profile.html?u=" + encodeURIComponent(username) }, "@" + username);
	}

	function renderChrome() {
		const links = el("nav", { id: "nav_links" });
		if (user) {
			links.append(
				el("a", { href: ROOT + "pages/feed.html" }, "Feed"),
				el("a", { href: ROOT + "pages/about.html" }, "About"),
				el("a", { href: ROOT + "pages/profile.html" }, "@" + user.username),
				el("a", {
					href: "#",
					onclick: async (e) => {
						e.preventDefault();
						await API.logout();
						location.href = ROOT + "index.html";
					}
				}, "Log out")
			);
		} else {
			links.append(
				el("a", { href: ROOT + "pages/about.html" }, "About"),
				el("a", { class: "btn btn_outline", href: ROOT + "pages/login.html" }, "Log in"),
				el("a", { class: "btn btn_orange", href: ROOT + "pages/signup.html" }, "Sign up")
			);
		}
		$("#top_bar").replaceChildren(
			el("a", { id: "logo", href: ROOT + (user ? "pages/feed.html" : "index.html") }, "AlaWabalo"),
			links
		);

		$("#site_footer").replaceChildren(
			"AlaWabalo - a small community with no tracking. ",
			el("a", { href: ROOT + "pages/about.html" }, "About"),
			el("a", { href: ROOT + "pages/privacy.html" }, "Privacy")
		);
	}

	/* POST CARD
	   The server sends each post with: id, author_username, topic, title, body, audience,
	   created_at, score, my_vote, comment_count */
	function postCard(post, full, onChange) {

		async function sendVote(value) {
			const res = await API.vote(post.id, value);
			if (failed(res)) return;
			onChange();
		}

		const up = el("button", {
			class: "vote_btn" + (post.my_vote === 1 ? " active_up" : ""),
			type: "button", "aria-label": "Upvote",
			onclick: () => sendVote(1)
		}, "\u25B2");
		const down = el("button", {
			class: "vote_btn" + (post.my_vote === -1 ? " active_down" : ""),
			type: "button", "aria-label": "Downvote",
			onclick: () => sendVote(-1)
		}, "\u25BC");

		const postUrl = ROOT + "pages/post.html?id=" + encodeURIComponent(post.id);
		const title = full
			? el("h2", { class: "post_title" }, post.title)
			: el("a", { class: "post_title", href: postUrl }, post.title);

		const footer = el("div", { class: "post_footer" },
			el("a", { href: postUrl }, post.comment_count + " comments")
		);
		if (post.author_id === user.id) {
			footer.append(el("button", {
				class: "small_btn", type: "button",
				onclick: async () => {
					if (!confirm("Delete this post?")) return;
					const res = await API.deletePost(post.id);
					if (failed(res)) return;
					if (full) location.href = ROOT + "pages/feed.html"; else onChange();
				}
			}, "Delete"));
		}

		return el("article", { class: "post_card" },
			el("div", { class: "vote_col" }, up, el("span", { class: "score" }, String(post.score)), down),
			el("div", { class: "post_main" },
				el("div", { class: "post_meta" },
					"#" + post.topic + " \u00B7 Posted by ", authorLink(post.author_username),
					" \u00B7 " + timeAgo(post.created_at),
					post.audience === "me" ? " \u00B7 Only me" : ""),
				title,
				post.body ? el("div", { class: "post_body" }, post.body) : null,
				footer
			)
		);
	}

	function drawPosts(container, posts, emptyText, onChange) {
		container.replaceChildren(...(posts.length
			? posts.map(p => postCard(p, false, onChange))
			: [el("p", { class: "muted center" }, emptyText)]));
	}

	const pages = {

		home() {
			if (!user) return;
			$("#row_hero_buttons").replaceChildren(
				el("a", { class: "btn btn_orange", href: "pages/feed.html" }, "Go to your feed")
			);
		},

		signup() {
			$("#signup_form").addEventListener("submit", async (e) => {
				e.preventDefault();
				const pass = $("#password").value;
				if (pass !== $("#confirm").value) return showMessage("Passwords do not match.", "error");
				const agree = $("#agree");
				if (agree && !agree.checked) return showMessage("Please agree to the privacy terms.", "error");
				const res = await API.register($("#username").value.trim(), pass, $("#display_name").value.trim());
				if (failed(res)) return;
				location.href = ROOT + "pages/feed.html";
			});
		},

		login() {
			$("#login_form").addEventListener("submit", async (e) => {
				e.preventDefault();
				const res = await API.login($("#username").value.trim(), $("#password").value);
				if (failed(res)) return;
				location.href = ROOT + "pages/feed.html";
			});
		},

		feed() {
			fillSelect($("#post_topic"), API.TOPICS.map(t => ({ value: t, label: t })));
			fillSelect($("#topic_filter"), [{ value: "all", label: "All topics" }]
				.concat(API.TOPICS.map(t => ({ value: t, label: t }))));

			async function render() {
				const res = await API.getPosts($("#topic_filter").value);
				if (failed(res)) return;
				drawPosts($("#post_list"), res.data, "No posts here yet. Be the first!", render);
			}

			$("#topic_filter").addEventListener("change", render);
			$("#post_form").addEventListener("submit", async (e) => {
				e.preventDefault();
				const form = e.target;
				const audience = document.querySelector('input[name="audience"]:checked').value;
				const res = await API.addPost($("#post_topic").value, $("#post_title").value, $("#post_body").value, audience);
				if (failed(res)) return;
				form.reset();
				$("#message").hidden = true;
				render();
			});
			render();
		},

		async post() {
			const id = new URLSearchParams(location.search).get("id");
			const first = await API.getPost(id);

			if (!first.ok) {
				$("#post_detail").replaceChildren(el("p", { class: "card" }, "This post does not exist or is private."));
				$("#comment_box").hidden = true;
				return;
			}

			async function render() {
				const res = await API.getPost(id);
				if (failed(res)) return;
				$("#post_detail").replaceChildren(postCard(res.data, true, render));

				const cres = await API.getComments(id);
				if (failed(cres)) return;
				const comments = cres.data;
				$("#comment_count").textContent = comments.length + (comments.length === 1 ? " comment" : " comments");
				$("#comment_list").replaceChildren(...comments.map(c => el("div", { class: "comment" },
					el("div", { class: "post_meta" }, authorLink(c.author_username), " \u00B7 " + timeAgo(c.created_at)),
					el("div", { class: "post_body" }, c.text),
					c.author_id === user.id
						? el("button", {
							class: "small_btn", type: "button",
							onclick: async () => { if (failed(await API.deleteComment(c.id))) return; render(); }
						}, "Delete")
						: null
				)));
			}

			$("#comment_form").addEventListener("submit", async (e) => {
				e.preventDefault();
				const form = e.target;
				const res = await API.addComment(id, $("#comment_text").value);
				if (failed(res)) return;
				form.reset();
				render();
			});
			render();
		},

		async profile() {
			const name = new URLSearchParams(location.search).get("u") || user.username;
			const res = await API.getProfile(name);

			if (!res.ok) {
				$("#box_profile_header").replaceChildren(el("p", { class: "card" },
					res.status === 404 ? "User not found." : res.error));
				$("#row_profile_stats").hidden = true;
				$("#row_tabs").hidden = true;
				return;
			}

			const target = res.data;   /* the profile, with its posts and comments inside */
			const own = !!target.is_own;

			function drawHeader() {
				$("#profile_avatar").textContent = target.display_name.charAt(0).toUpperCase();
				$("#profile_name").textContent = target.display_name;
				$("#profile_handle").textContent = "@" + target.username + (target.is_private ? " \u00B7 Private" : "");
				$("#profile_bio").textContent = target.hidden ? "" : (target.bio || (own ? "No bio yet." : ""));
				$("#profile_joined").textContent = target.hidden ? "" :
					"Joined " + new Date(target.created_at).toLocaleDateString(undefined, { month: "long", year: "numeric" });
			}
			drawHeader();

			if (target.hidden) {
				$("#row_profile_stats").hidden = true;
				$("#row_tabs").hidden = true;
				$("#profile_comments").hidden = true;
				$("#profile_posts").replaceChildren(el("p", { class: "muted" }, "This profile is private."));
				return;
			}

			function draw() {
				$("#stat_posts").textContent = target.post_count;
				$("#stat_comments").textContent = target.comment_count;
				$("#stat_score").textContent = target.score;

				drawPosts($("#profile_posts"), target.posts, "No posts yet.", reload);

				$("#profile_comments").replaceChildren(...(target.comments.length
					? target.comments.map(c => el("div", { class: "card" },
						el("div", { class: "post_meta" }, "On ",
							el("a", { href: ROOT + "pages/post.html?id=" + encodeURIComponent(c.post_id) }, c.post_title),
							" \u00B7 " + timeAgo(c.created_at)),
						el("div", { class: "post_body" }, c.text)))
					: [el("p", { class: "muted center" }, "No comments yet.")]));
			}

			async function reload() {
				const r = await API.getProfile(target.username);
				if (failed(r)) return;
				Object.assign(target, r.data);
				draw();
			}
			draw();

			function showTab(which) {
				$("#tab_posts").classList.toggle("active_tab", which === "posts");
				$("#tab_comments").classList.toggle("active_tab", which === "comments");
				$("#profile_posts").hidden = which !== "posts";
				$("#profile_comments").hidden = which !== "comments";
			}
			$("#tab_posts").addEventListener("click", () => showTab("posts"));
			$("#tab_comments").addEventListener("click", () => showTab("comments"));
			showTab("posts");

			if (!own) return;

			$("#edit_btn").hidden = false;
			$("#box_danger_zone").hidden = false;

			function closeForm() {
				$("#edit_form").hidden = true;
				$("#edit_btn").hidden = false;
			}

			$("#edit_btn").addEventListener("click", () => {
				$("#edit_name").value = target.display_name;
				$("#edit_bio").value = target.bio;
				$("#edit_private").checked = target.is_private;
				$("#message").hidden = true;
				$("#edit_form").hidden = false;
				$("#edit_btn").hidden = true;
			});

			$("#cancel_edit").addEventListener("click", closeForm);

			$("#edit_form").addEventListener("submit", async (e) => {
				e.preventDefault();
				const r = await API.updateProfile({
					display_name: $("#edit_name").value.trim() || target.username,
					bio: $("#edit_bio").value.trim(),
					is_private: $("#edit_private").checked
				});
				if (failed(r)) return;
				Object.assign(target, r.data);
				drawHeader();
				closeForm();
				showMessage("Profile saved.", "success");
			});
		}
	};

	/* The delete button in profile.html calls this */
	window.deleteAccount = async function () {
		if (!confirm("Delete your account and all your posts and comments? This cannot be undone.")) return;
		const res = await API.deleteAccount();
		if (failed(res)) return;
		location.href = ROOT + "index.html";
	};

	renderChrome();
	if (pages[PAGE]) await pages[PAGE]();

})();
