import { createApp } from "vue";
import { createRouter, createWebHistory } from "vue-router";
import App from "./App.vue";
import "./style.css";

import Overview from "./pages/Overview.vue";
import MyWork from "./pages/MyWork.vue";
import Projects from "./pages/Projects.vue";
import Board from "./pages/Board.vue";
import People from "./pages/People.vue";

const router = createRouter({
	history: createWebHistory("/vellox"),
	routes: [
		{ path: "/", name: "home", component: { render: () => null } },
		{ path: "/overview", name: "overview", component: Overview },
		{ path: "/my-work", name: "my-work", component: MyWork },
		{ path: "/projects", name: "projects", component: Projects },
		{ path: "/projects/:name", name: "board", component: Board, props: true },
		{ path: "/people", name: "people", component: People },
		{ path: "/:rest(.*)*", redirect: "/" },
	],
});

createApp(App).use(router).mount("#app");
