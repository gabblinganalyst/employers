(function () {
  "use strict";

  var state = {
    area: "Singapore",
    datasets: {},
    labels: {},
    symbols: { by_company: {}, by_symbol: {} }
  };

  function el(id) {
    return document.getElementById(id);
  }

  function fetchJson(url) {
    return fetch(url).then(function (resp) {
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      return resp.json();
    });
  }

  function dataFileForArea(area) {
    return area === "Singapore" ? "./data/employers-sg.json" : "./data/employers-us.json";
  }

  function setOptions(selectEl, values, defaultLabel) {
    selectEl.innerHTML = "";
    var allOpt = document.createElement("option");
    allOpt.value = "";
    allOpt.textContent = defaultLabel || "All";
    selectEl.appendChild(allOpt);
    (values || []).forEach(function (item) {
      if (item && typeof item === "object" && Array.isArray(item.labels)) {
        var grp = document.createElement("optgroup");
        grp.label = item.layer;
        item.labels.forEach(function (lbl) {
          var opt = document.createElement("option");
          opt.value = item.layer + ": " + lbl;
          opt.textContent = lbl;
          grp.appendChild(opt);
        });
        selectEl.appendChild(grp);
      } else if (item && typeof item === "object" && Array.isArray(item.roles)) {
        var rgrp = document.createElement("optgroup");
        rgrp.label = item.layer;
        item.roles.forEach(function (role) {
          var opt = document.createElement("option");
          opt.value = role;
          opt.textContent = role;
          rgrp.appendChild(opt);
        });
        selectEl.appendChild(rgrp);
      } else if (item && typeof item === "object" && Array.isArray(item.cities)) {
        var cgrp = document.createElement("optgroup");
        cgrp.label = (item.flag ? item.flag + " " : "") + item.area;
        item.cities.forEach(function (city) {
          var opt = document.createElement("option");
          opt.value = city.value;
          opt.textContent = city.name;
          cgrp.appendChild(opt);
        });
        selectEl.appendChild(cgrp);
      } else {
        var sopt = document.createElement("option");
        sopt.value = String(item);
        sopt.textContent = String(item);
        selectEl.appendChild(sopt);
      }
    });
  }

  function companySupplyChains(company) {
    var entry = state.labels[company];
    if (!entry) return [];
    var out = [];
    if (entry.primary) out.push(entry.primary);
    if (Array.isArray(entry.secondary)) {
      entry.secondary.forEach(function (v) {
        if (out.indexOf(v) === -1) out.push(v);
      });
    }
    return out;
  }

  function populateControls(meta) {
    var areaSel = el("areaSelect");
    var knownAreas = ["Singapore"].concat(Object.keys(meta.area_data || {}));
    if (areaSel && areaSel.options.length !== knownAreas.length) {
      areaSel.innerHTML = "";
      knownAreas.forEach(function (a) {
        var opt = document.createElement("option");
        opt.value = a;
        opt.textContent = a;
        areaSel.appendChild(opt);
      });
    }
    if (areaSel) areaSel.value = state.area;

    setOptions(el("ecosystemFilter"), meta.ecosystem_categories, "All ecosystems");
    setOptions(el("supplyChainFilter"), meta.supply_chain_categories, "All supply chains");
    setOptions(
      el("roleFilter"),
      (meta.role_category_groups && meta.role_category_groups.length)
        ? meta.role_category_groups
        : meta.role_categories,
      "All roles"
    );
    setOptions(el("degreeFilter"), meta.degree_levels, "All degrees");
    setOptions(el("peopleLangFilter"), meta.people_languages, "All people languages");
    setOptions(el("progLangFilter"), meta.programming_languages, "All programming languages");
    setOptions(el("locationFilter"), meta.city_groups, "All cities");
  }

  function readQueryIntoControls() {
    var params = new URLSearchParams(window.location.search);
    if (params.get("q")) el("searchInput").value = params.get("q");
    var map = {
      ecosystem: "ecosystemFilter",
      supply_chain: "supplyChainFilter",
      role: "roleFilter",
      degree: "degreeFilter",
      people_lang: "peopleLangFilter",
      prog_lang: "progLangFilter",
      location: "locationFilter"
    };
    Object.keys(map).forEach(function (key) {
      var val = params.get(key);
      if (val && el(map[key])) {
        el(map[key]).value = val;
      }
    });
  }

  function syncUrlParams() {
    var params = new URLSearchParams();
    if (state.area && state.area !== "Singapore") params.set("area", state.area);
    var map = {
      q: el("searchInput").value.trim(),
      ecosystem: el("ecosystemFilter").value,
      supply_chain: el("supplyChainFilter").value,
      role: el("roleFilter").value,
      degree: el("degreeFilter").value,
      people_lang: el("peopleLangFilter").value,
      prog_lang: el("progLangFilter").value,
      location: el("locationFilter").value
    };
    Object.keys(map).forEach(function (k) {
      if (map[k]) params.set(k, map[k]);
    });
    var qs = params.toString();
    var target = window.location.pathname + (qs ? "?" + qs : "");
    window.history.replaceState(null, "", target);
  }

  function renderTable() {
    var doc = state.datasets[state.area];
    if (!doc || !doc.metadata) return;
    var meta = doc.metadata;
    var query = el("searchInput").value.trim().toLowerCase();
    var eco = el("ecosystemFilter").value;
    var sc = el("supplyChainFilter").value;
    var role = el("roleFilter").value;
    var deg = el("degreeFilter").value;
    var plang = el("peopleLangFilter").value;
    var proglang = el("progLangFilter").value;
    var loc = el("locationFilter").value;

    var baseList = (meta.employers_list || []).filter(function (name) {
      if (state.area !== "Singapore") {
        var areas = (meta.employer_areas || {})[name] || [];
        if (areas.indexOf(state.area) === -1) return false;
      }
      var symInfo = (state.symbols.by_company || {})[name];
      if (query) {
        var nameHit = name.toLowerCase().indexOf(query) !== -1;
        var symHit = symInfo && symInfo.symbol && symInfo.symbol.toLowerCase().indexOf(query) !== -1;
        if (!nameHit && !symHit) return false;
      }
      if (eco) {
        var ecos = (meta.employer_ecosystems || {})[name] || [];
        if (ecos.indexOf(eco) === -1) return false;
      }
      if (sc) {
        var scs = companySupplyChains(name);
        if (scs.indexOf(sc) === -1) return false;
      }
      if (role) {
        var roles = (meta.employer_role_categories || {})[name] || [];
        if (roles.indexOf(role) === -1) return false;
      }
      if (deg) {
        var degs = (meta.employer_degree_levels || {})[name] || [];
        if (degs.indexOf(deg) === -1) return false;
      }
      if (plang) {
        var plangs = (meta.employer_people_languages || {})[name] || [];
        if (plangs.indexOf(plang) === -1) return false;
      }
      if (proglang) {
        var cprogs = (meta.employer_programming_languages || {})[name] || [];
        if (cprogs.indexOf(proglang) === -1) return false;
      }
      if (loc) {
        var cities = (meta.employer_cities || {})[name] || [];
        var careas = (meta.employer_areas || {})[name] || [];
        if (cities.indexOf(loc) === -1 && careas.indexOf(loc) === -1) return false;
      }
      return true;
    });

    var tbody = el("employersTableBody");
    tbody.innerHTML = "";
    var frag = document.createDocumentFragment();
    baseList.forEach(function (name) {
      var tr = document.createElement("tr");
      var symInfo = (state.symbols.by_company || {})[name];
      var symTd = document.createElement("td");
      if (symInfo && symInfo.symbol) {
        var badge = document.createElement("span");
        badge.className = "badge badge-ticker";
        badge.textContent = symInfo.symbol;
        symTd.appendChild(badge);
      } else {
        symTd.textContent = "-";
      }

      var nameTd = document.createElement("td");
      var url = (meta.source_company_urls || {})[name];
      if (url && /^https?:\/\//i.test(url)) {
        var a = document.createElement("a");
        a.href = url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        a.textContent = name;
        nameTd.appendChild(a);
      } else {
        nameTd.textContent = name;
      }

      var ecoTd = document.createElement("td");
      var ecos = (meta.employer_ecosystems || {})[name] || [];
      ecoTd.textContent = ecos.length ? ecos.join(", ") : "-";

      var scTd = document.createElement("td");
      var scs = companySupplyChains(name);
      scTd.textContent = scs.length ? scs.join("; ") : "-";

      var locTd = document.createElement("td");
      var locs = (meta.employer_cities || {})[name] || (meta.employer_areas || {})[name] || [];
      locTd.textContent = locs.length ? locs.join(", ") : "-";

      tr.appendChild(symTd);
      tr.appendChild(nameTd);
      tr.appendChild(ecoTd);
      tr.appendChild(scTd);
      tr.appendChild(locTd);
      frag.appendChild(tr);
    });
    tbody.appendChild(frag);
    el("resultsCount").textContent = baseList.length + " employers shown";
    var ts = meta.extraction_timestamp_most_recent || "";
    el("freshnessInfo").textContent = ts ? "Updated: " + ts.slice(0, 10) : "";
    updateFilterToggleLabel();
    syncUrlParams();
    window.dispatchEvent(new CustomEvent("slice-updated"));
  }

  function updateFilterToggleLabel() {
    var btn = el("toggleFiltersBtn");
    var panel = el("filtersPanel");
    if (!btn || !panel) return;
    var active = state.area && state.area !== "Singapore" ? 1 : 0;
    [
      "locationFilter",
      "ecosystemFilter",
      "supplyChainFilter",
      "roleFilter",
      "degreeFilter",
      "peopleLangFilter",
      "progLangFilter"
    ].forEach(function (id) {
      if (el(id) && el(id).value) active += 1;
    });
    var isOpen = panel.classList.contains("is-open");
    btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    var base = isOpen ? "Hide filters" : "Filters";
    btn.textContent = active > 0 ? base + " (" + active + ")" : base;
  }

  function loadAreaAndRender(area) {
    state.area = area || "Singapore";
    if (state.datasets[state.area]) {
      populateControls(state.datasets[state.area].metadata || {});
      readQueryIntoControls();
      renderTable();
      return Promise.resolve();
    }
    return fetchJson(dataFileForArea(state.area))
      .then(function (doc) {
        state.datasets[state.area] = doc;
        populateControls(doc.metadata || {});
        readQueryIntoControls();
        renderTable();
      })
      .catch(function () {
        el("resultsCount").textContent = "Dataset unavailable for " + state.area;
      });
  }

  function bindEvents() {
    var controls = [
      "searchInput",
      "ecosystemFilter",
      "supplyChainFilter",
      "roleFilter",
      "degreeFilter",
      "peopleLangFilter",
      "progLangFilter",
      "locationFilter"
    ];
    controls.forEach(function (id) {
      var node = el(id);
      if (!node) return;
      var ev = id === "searchInput" ? "input" : "change";
      node.addEventListener(ev, renderTable);
    });
    el("areaSelect").addEventListener("change", function () {
      loadAreaAndRender(el("areaSelect").value);
    });
    el("clearFiltersBtn").addEventListener("click", function () {
      el("searchInput").value = "";
      [
        "ecosystemFilter",
        "supplyChainFilter",
        "roleFilter",
        "degreeFilter",
        "peopleLangFilter",
        "progLangFilter",
        "locationFilter"
      ].forEach(function (id) {
        if (el(id)) el(id).value = "";
      });
      renderTable();
    });
    var toggleBtn = el("toggleFiltersBtn");
    var panel = el("filtersPanel");
    if (toggleBtn && panel) {
      toggleBtn.addEventListener("click", function () {
        panel.classList.toggle("is-open");
        updateFilterToggleLabel();
      });
    }
  }

  function boot() {
    if (!el("employersTableBody")) return;
    bindEvents();
    var params = new URLSearchParams(window.location.search);
    var startArea = params.get("area") || "Singapore";
    Promise.all([
      fetchJson("./data/employer_labels.json").catch(function () { return {}; }),
      fetchJson("./data/security_symbols.json").catch(function () {
        return { by_company: {}, by_symbol: {} };
      })
    ]).then(function (res) {
      state.labels = res[0] || {};
      state.symbols = res[1] || { by_company: {}, by_symbol: {} };
      return loadAreaAndRender(startArea);
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
