(() => {
  const navButtons = document.querySelectorAll(".nav-item[data-view]");
  const cardButtons = document.querySelectorAll(".feature-card[data-view]");
  const views = {
    home: document.getElementById("view-home"),
    forecasting: document.getElementById("view-forecasting"),
    news: document.getElementById("view-news"),
    methodology: document.getElementById("view-methodology"),
  };

  const selectorView = document.getElementById("forecast-selector-view");
  const detailView = document.getElementById("forecast-detail-view");
  const overallContainer = document.getElementById("overall-forecast-container");
  const subcatContainer = document.getElementById("subcat-forecast-container");
  const tabOverall = document.getElementById("tab-overall");
  const tabSubcategory = document.getElementById("tab-subcategory");
  const subcatLocationSelect = document.getElementById("subcat-location-select");
  const subcatStatus = document.getElementById("subcat-status");
  const subcatLayout = document.getElementById("subcat-layout");
  const subcatList = document.getElementById("subcat-list");
  const searchInput = document.getElementById("location-search");
  const locationGrid = document.getElementById("location-grid");
  const locationsStatus = document.getElementById("locations-status");
  const locationEmpty = document.getElementById("location-empty");
  const countBadge = document.getElementById("location-count-badge");
  const backBtn = document.getElementById("back-to-locations");

  let allLocations = [];
  let locationsLoaded = false;
  let subcatLocationsLoaded = false;
  let currentSubcategories = [];
  let newsLoaded = false;
  let allNewsArticles = [];
  let activeNewsCategory = "All";

  function switchView(viewName) {
    if (!views[viewName]) return;

    Object.entries(views).forEach(([key, el]) => {
      el.classList.toggle("active", key === viewName);
    });

    navButtons.forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });

    if (viewName === "forecasting") {
      showLocationSelector();
      if (!locationsLoaded) {
        loadLocations();
      }
    } else if (viewName === "news" && !newsLoaded) {
      loadNews();
    }
  }

  function showLocationSelector() {
    detailView.hidden = true;
    selectorView.hidden = false;
  }

  navButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  cardButtons.forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  backBtn.addEventListener("click", showLocationSelector);

  tabOverall.addEventListener("click", () => {
    tabOverall.classList.add("active");
    tabOverall.setAttribute("aria-selected", "true");
    tabSubcategory.classList.remove("active");
    tabSubcategory.setAttribute("aria-selected", "false");
    overallContainer.hidden = false;
    subcatContainer.hidden = true;
  });

  tabSubcategory.addEventListener("click", () => {
    tabSubcategory.classList.add("active");
    tabSubcategory.setAttribute("aria-selected", "true");
    tabOverall.classList.remove("active");
    tabOverall.setAttribute("aria-selected", "false");
    overallContainer.hidden = true;
    subcatContainer.hidden = false;
    if (!subcatLocationsLoaded) {
      loadSubcatLocations();
    }
  });

  subcatLocationSelect.addEventListener("change", () => {
    if (subcatLocationSelect.value) {
      loadSubcatForecasts(subcatLocationSelect.value);
    }
  });

  searchInput.addEventListener("input", () => {
    const query = searchInput.value.trim().toLowerCase();
    const filtered = allLocations.filter((loc) =>
      loc.location.toLowerCase().includes(query)
    );
    renderLocationCards(filtered);
  });

  async function loadLocations() {
    try {
      const response = await fetch("/api/locations");
      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      allLocations = data.locations || [];
      locationsLoaded = true;
      locationsStatus.hidden = true;
      locationGrid.hidden = false;
      countBadge.textContent = `${allLocations.length} Locations`;
      countBadge.hidden = false;
      renderLocationCards(allLocations);
    } catch (err) {
      locationsStatus.textContent = `Failed to load locations: ${err.message}`;
      locationsStatus.classList.add("error");
    }
  }

  function getModelDescription(modelName) {
    const m = String(modelName || "").toLowerCase();
    if (m.includes("damped drift")) {
      return "Projects the observed trend while gradually reducing its influence over time. This helps moderate longer-term projections.";
    }
    if (m.includes("log-drift")) {
      return "Identifies and extends the historical trend using a logarithmic approach. Future values are estimated based on the observed pattern.";
    }
    if (m.includes("naive")) {
      return "Uses the most recent observed value as the baseline for future forecasts. It does not assume a continuing upward or downward trend.";
    }
    return "Selected statistical forecasting baseline for this location.";
  }

  function renderLocationCards(locations) {
    locationGrid.innerHTML = "";
    if (!locations.length) {
      locationGrid.hidden = true;
      locationEmpty.hidden = false;
      return;
    }

    locationEmpty.hidden = true;
    locationGrid.hidden = false;

    locations.forEach((item) => {
      const card = document.createElement("button");
      card.type = "button";
      card.className = `location-card${item.location === "All India" ? " is-national" : ""}`;

      const modelName = item.selected_model || "Model N/A";
      const desc = getModelDescription(modelName);

      card.innerHTML = `
        <div class="location-card-header">
          <div class="location-card-name">${item.location}</div>
          <p class="location-card-desc">${desc}</p>
        </div>
        <span class="location-card-badge">${modelName}</span>
      `;

      card.addEventListener("click", () => openLocationForecast(item.location));
      locationGrid.appendChild(card);
    });
  }

  async function openLocationForecast(locationName) {
    selectorView.hidden = true;
    detailView.hidden = false;

    const detailStatus = document.getElementById("detail-status");
    const detailContent = document.getElementById("detail-content");
    const titleEl = document.getElementById("detail-location-title");
    const eyebrowEl = document.getElementById("detail-eyebrow");
    const modelBadge = document.getElementById("model-badge");
    const dampingBadge = document.getElementById("damping-badge");

    titleEl.textContent = locationName;
    eyebrowEl.textContent =
      locationName === "All India"
        ? "National Cybercrime Forecast"
        : "State / UT Cybercrime Forecast";
    modelBadge.hidden = true;
    dampingBadge.hidden = true;
    detailContent.hidden = true;
    detailStatus.classList.remove("error");
    detailStatus.textContent = `Loading forecast for ${locationName}…`;
    detailStatus.hidden = false;

    try {
      const response = await fetch(`/api/forecast/${encodeURIComponent(locationName)}`);
      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      if (data.selected_model) {
        modelBadge.textContent = `Model: ${data.selected_model}`;
        modelBadge.hidden = false;
      }

      if (data.damping_factor !== null && data.damping_factor !== undefined) {
        dampingBadge.textContent = `Damping (phi): ${data.damping_factor}`;
        dampingBadge.hidden = false;
      }

      populateMetrics(data);
      renderGraphA(data);
      renderGraphB(data);
      renderForecastExplanation(data);

      detailStatus.hidden = true;
      detailContent.hidden = false;
      smoothScrollToGraphA();
    } catch (err) {
      detailStatus.textContent = `Failed to load forecast: ${err.message}`;
      detailStatus.classList.add("error");
    }
  }

  let activeScrollAnim = null;

  function smoothScrollToGraphA() {
    const graphAPanel = document.getElementById("graph-a-panel");
    if (!graphAPanel) return;

    if (activeScrollAnim !== null) {
      cancelAnimationFrame(activeScrollAnim);
      activeScrollAnim = null;
    }

    const startY = window.scrollY;
    const rect = graphAPanel.getBoundingClientRect();
    const targetY = Math.max(0, startY + rect.top - 72);
    const distance = targetY - startY;
    if (Math.abs(distance) < 4) return;

    const duration = 520;
    let startTime = null;
    let cancelled = false;

    const cancelScroll = () => {
      cancelled = true;
      if (activeScrollAnim !== null) {
        cancelAnimationFrame(activeScrollAnim);
        activeScrollAnim = null;
      }
      cleanup();
    };

    const onKeyDown = (e) => {
      if (["ArrowUp", "ArrowDown", "PageUp", "PageDown", "Home", "End", "Space", " "].includes(e.key)) {
        cancelScroll();
      }
    };

    const cleanup = () => {
      window.removeEventListener("wheel", cancelScroll);
      window.removeEventListener("touchstart", cancelScroll);
      window.removeEventListener("keydown", onKeyDown);
    };

    window.addEventListener("wheel", cancelScroll, { passive: true });
    window.addEventListener("touchstart", cancelScroll, { passive: true });
    window.addEventListener("keydown", onKeyDown);

    const step = (ts) => {
      if (cancelled) return;
      if (startTime === null) startTime = ts;
      const elapsed = ts - startTime;
      const t = Math.min(elapsed / duration, 1);
      const ease = 1 - Math.pow(1 - t, 3);
      window.scrollTo(0, startY + distance * ease);
      if (t < 1) {
        activeScrollAnim = requestAnimationFrame(step);
      } else {
        activeScrollAnim = null;
        cleanup();
      }
    };

    activeScrollAnim = requestAnimationFrame(step);
  }

  const LOCATION_LANGUAGES = {
    "All India": { code: "hi", label: "Hindi" },
    "Uttar Pradesh": { code: "hi", label: "Hindi" },
    "Rajasthan": { code: "hi", label: "Hindi" },
    "Bihar": { code: "hi", label: "Hindi" },
    "Jharkhand": { code: "hi", label: "Hindi" },
    "Karnataka": { code: "kn", label: "Kannada" },
    "Telangana": { code: "te", label: "Telugu" },
    "Andhra Pradesh": { code: "te", label: "Telugu" },
    "Maharashtra": { code: "mr", label: "Marathi" },
    "Assam": { code: "as", label: "Assamese" },
    "Odisha": { code: "or", label: "Odia" },
    "Tamil Nadu": { code: "ta", label: "Tamil" },
    "Gujarat": { code: "gu", label: "Gujarati" },
    "Kerala": { code: "ml", label: "Malayalam" },
  };

  const EXPLANATION_TEMPLATES = {
    en: {
      logDrift: (v) => `Based on the historical data, the selected model extends the observed trend into the coming years, with the forecast reaching approximately ${v} reported cases by 2027.`,
      dampedDrift: (v) => `The selected model projects the observed trend while gradually reducing its influence over time, estimating approximately ${v} reported cases by 2027.`,
      naive: (v) => `The selected model uses the latest reported value (${v}) as its baseline for future estimates, without assuming a continuing upward or downward trend.`,
    },
    hi: {
      logDrift: (v) => `ऐतिहासिक डेटा के आधार पर, चयनित मॉडल देखे गए रुझान को आने वाले वर्षों में आगे बढ़ाता है, और अनुमान है कि 2027 तक लगभग ${v} मामले दर्ज होंगे।`,
      dampedDrift: (v) => `चयनित मॉडल देखे गए रुझान को आगे बढ़ाता है लेकिन समय के साथ उसके प्रभाव को धीरे-धीरे कम करता है, और 2027 तक लगभग ${v} दर्ज मामलों का अनुमान लगाता है।`,
      naive: (v) => `चयनित मॉडल भविष्य के अनुमानों के लिए नवीनतम दर्ज मान (${v}) को आधार मानता है, और किसी निरंतर वृद्धि या गिरावट के रुझान की कल्पना नहीं करता।`,
    },
    kn: {
      logDrift: (v) => `ಐತಿಹಾಸಿಕ ದತ್ತಾಂಶದ ಆಧಾರದ ಮೇಲೆ, ಆಯ್ಕೆಯಾದ ಮಾದರಿಯು ಕಂಡುಬಂದ ಪ್ರವೃತ್ತಿಯನ್ನು ಮುಂದಿನ ವರ್ಷಗಳಿಗೆ ವಿಸ್ತರಿಸುತ್ತದೆ ಮತ್ತು 2027ರ ವೇಳೆಗೆ ಸುಮಾರು ${v} ಪ್ರಕರಣಗಳು ವರದಿಯಾಗುವ ಅಂದಾಜು ಮಾಡುತ್ತದೆ.`,
      dampedDrift: (v) => `ಆಯ್ಕೆಯಾದ ಮಾದರಿಯು ಕಂಡುಬಂದ ಪ್ರವೃತ್ತಿಯನ್ನು ಮುಂದುವರಿಸುತ್ತಾ ಕಾಲಕ್ರಮೇಣ ಅದರ ಪ್ರಭಾವವನ್ನು ಕ್ರಮೇಣ ಕಡಿಮೆ ಮಾಡುತ್ತದೆ ಮತ್ತು 2027ರ ವೇಳೆಗೆ ಸುಮಾರು ${v} ವರದಿಯಾದ ಪ್ರಕರಣಗಳನ್ನು ಅಂದಾಜಿಸುತ್ತದೆ.`,
      naive: (v) => `ಆಯ್ಕೆಯಾದ ಮಾದರಿಯು ಭವಿಷ್ಯದ ಅಂದಾಜುಗಳಿಗೆ ಇತ್ತೀಚಿನ ವರದಿಯಾದ ಮೌಲ್ಯವನ್ನು (${v}) ಆಧಾರವಾಗಿ ಬಳಸುತ್ತದೆ, ಮತ್ತು ನಿರಂತರ ಏರಿಕೆ ಅಥವಾ ಇಳಿಕೆಯ ಪ್ರವೃತ್ತಿಯನ್ನು ಊಹಿಸುವುದಿಲ್ಲ.`,
    },
    te: {
      logDrift: (v) => `చారిత్రక డేటా ఆధారంగా, ఎంచుకున్న మోడల్ గమనించిన ధోరణిని రాబోయే సంవత్సరాలకు విస్తరిస్తుంది మరియు 2027 నాటికి సుమారు ${v} నమోదైన కేసులు ఉంటాయని అంచనా వేస్తుంది.`,
      dampedDrift: (v) => `ఎంచుకున్న మోడల్ గమనించిన ధోరణిని కొనసాగిస్తూ కాలక్రమేణా దాని ప్రభావాన్ని క్రమంగా తగ్గిస్తుంది మరియు 2027 నాటికి సుమారు ${v} నమోదైన కేసులను అంచనా వేస్తుంది.`,
      naive: (v) => `ఎంచుకున్న మోడల్ భవిష్యత్ అంచనాల కోసం తాజాగా నమోదైన విలువను (${v}) ఆధారంగా ఉపయోగిస్తుంది, కొనసాగుతున్న పెరుగుదల లేదా తగ్గుదల ధోరణిని ఊహించదు.`,
    },
    mr: {
      logDrift: (v) => `ऐतिहासिक डेटाच्या आधारे, निवडलेले मॉडेल दिसलेला कल पुढील वर्षांमध्ये वाढवते आणि 2027 पर्यंत सुमारे ${v} नोंदवलेले गुन्हे होण्याचा अंदाज वर्तवते.`,
      dampedDrift: (v) => `निवडलेले मॉडेल दिसलेला कल पुढे नेते पण कालांतराने त्याचा प्रभाव हळूहळू कमी करते आणि 2027 पर्यंत सुमारे ${v} नोंदवलेल्या प्रकरणांचा अंदाज लावते.`,
      naive: (v) => `निवडलेले मॉडेल भविष्यातील अंदाजांसाठी सर्वात अलीकडील नोंदवलेले मूल्य (${v}) आधार म्हणून वापरते आणि सतत वाढ किंवा घट होणारा कल गृहीत धरत नाही.`,
    },
    as: {
      logDrift: (v) => `ঐতিহাসিক তথ্যৰ ভিত্তিত নিৰ্বাচিত মডেলটোৱে লক্ষ্য কৰা ধাৰাটো অহা বছৰবোৰলৈ বিস্তাৰ কৰে আৰু ২০২৭ চনৰ ভিতৰত প্ৰায় ${v} টা গোচৰ পঞ্জীয়ন হোৱাৰ পূৰ্বানুমান কৰে।`,
      dampedDrift: (v) => `নিৰ্বাচিত মডেলটোৱে লক্ষ্য কৰা ধাৰাটো আগবঢ়াই নিয়াৰ লগতে সময়ৰ সৈতে ইয়াৰ প্ৰভাৱ ক্ৰমান্বয়ে হ্ৰাস কৰে আৰু ২০২৭ চনৰ ভিতৰত প্ৰায় ${v} টা গোচৰৰ পূৰ্বানুমান কৰে।`,
      naive: (v) => `নিৰ্বাচিত মডেলটোৱে ভৱিষ্যতৰ অনুমানৰ বাবে শেহতীয়াকৈ পঞ্জীয়ন হোৱা মান (${v}) আধাৰ হিচাপে ব্যৱহাৰ কৰে আৰু ধাৰাবাহিক বৃদ্ধি বা হ্ৰাসৰ ধাৰা ধৰি নলয়।`,
    },
    or: {
      logDrift: (v) => `ଐତିହାସିକ ତଥ୍ୟ ଆଧାରରେ, ଚୟନିତ ମଡେଲ୍ ଦେଖାଯାଇଥିବା ଧାରାକୁ ଆଗାମୀ ବର୍ଷଗୁଡ଼ିକୁ ବିସ୍ତାର କରେ ଏବଂ 2027 ସୁଦ୍ଧା ପ୍ରାୟ ${v} ମାମଲା ପଞ୍ଜୀକୃତ ହେବ ବୋଲି ପୂର୍ବାନୁମାନ କରେ।`,
      dampedDrift: (v) => `ଚୟନିତ ମଡେଲ୍ ଦେଖାଯାଇଥିବା ଧାରାକୁ ଆଗକୁ ବଢ଼ାଏ କିନ୍ତୁ ସମୟ ସହିତ ଏହାର ପ୍ରଭାବକୁ ଧୀରେ ଧୀରେ କମାଇଥାଏ ଏବଂ 2027 ସୁଦ୍ଧା ପ୍ରାୟ ${v} ପଞ୍ଜୀକୃତ ମାମଲାର ଆକଳନ କରେ।`,
      naive: (v) => `ଚୟନିତ ମଡେଲ୍ ଭବିଷ୍ୟତର ଆକଳନ ପାଇଁ ସର୍ବଶେଷ ପଞ୍ଜୀକୃତ ମୂଲ୍ୟ (${v}) କୁ ଆଧାର ଭାବେ ବ୍ୟବହାର କରେ ଏବଂ କୌଣସି ନିରନ୍ତର ବୃଦ୍ଧି କିମ୍ବା ହ୍ରାସର ଧାରା ଅନୁମାନ କରେ ନାହିଁ।`,
    },
    ta: {
      logDrift: (v) => `வரலாற்றுத் தரவின் அடிப்படையில், தேர்ந்தெடுக்கப்பட்ட மாதிரி காணப்பட்ட போக்கை வரும் ஆண்டுகளுக்கு நீட்டித்து, 2027க்குள் சுமார் ${v} வழக்குகள் பதிவாகும் என கணிக்கிறது.`,
      dampedDrift: (v) => `தேர்ந்தெடுக்கப்பட்ட மாதிரி காணப்பட்ட போக்கைத் தொடர்ந்து, காலப்போக்கில் அதன் தாக்கத்தை படிப்படியாகக் குறைத்து 2027க்குள் சுமார் ${v} பதிவான வழக்குகளை கணிக்கிறது.`,
      naive: (v) => `தேர்ந்தெடுக்கப்பட்ட மாதிரி எதிர்கால மதிப்பீடுகளுக்கு சமீபத்திய பதிவான மதிப்பை (${v}) அடிப்படையாகப் பயன்படுத்துகிறது; தொடர்ச்சியான உயர்வு அல்லது சரிவு போக்கை கருத்தில் கொள்ளாது.`,
    },
    gu: {
      logDrift: (v) => `ઐતિહાસિક ડેટાના આધારે, પસંદ કરેલ મોડેલ જોવા મળેલા વલણને આવનારા વર્ષોમાં આગળ વધારે છે અને 2027 સુધીમાં અંદાજે ${v} કેસ નોંધાવાની આગાહી કરે છે.`,
      dampedDrift: (v) => `પસંદ કરેલ મોડેલ જોવા મળેલા વલણને આગળ ધપાવે છે પરંતુ સમય જતાં તેની અસર ધીમે ધીમે ઘટાડે છે અને 2027 સુધીમાં અંદાજે ${v} નોંધાયેલા કેસોનો અંદાજ લગાવે છે.`,
      naive: (v) => `પસંદ કરેલ મોડેલ ભવિષ્યના અંદાજો માટે તાજેતરના નોંધાયેલા મૂલ્ય (${v}) ને આધાર તરીકે વાપરે છે અને સતત વધારા કે ઘટાડાનો વલણ ધારતું નથી.`,
    },
    ml: {
      logDrift: (v) => `ചരിത്രപരമായ ഡാറ്റയുടെ അടിസ്ഥാനത്തിൽ, തിരഞ്ഞെടുത്ത മോഡൽ നിരീക്ഷിച്ച പ്രവണത വരുന്ന വർഷങ്ങളിലേക്ക് വ്യാപിപ്പിക്കുകയും 2027-ഓടെ ഏകദേശം ${v} കേസുകൾ റിപ്പോർട്ട് ചെയ്യപ്പെടുമെന്ന് പ്രവചിക്കുകയും ചെയ്യുന്നു.`,
      dampedDrift: (v) => `തിരഞ്ഞെടുത്ത മോഡൽ നിരീക്ഷിച്ച പ്രവണത തുടരുകയും കാലക്രമേണ അതിന്റെ സ്വാധീനം ക്രമേണ കുറയ്ക്കുകയും ചെയ്തുകൊണ്ട് 2027-ഓടെ ഏകദേശം ${v} കേസുകൾ ഉണ്ടാകുമെന്ന് കണക്കാക്കുന്നു.`,
      naive: (v) => `തിരഞ്ഞെടുത്ത മോഡൽ ഭാവിയിലെ കണക്കുകൾക്കായി ഏറ്റവും പുതിയ റിപ്പോർട്ട് ചെയ്ത മൂല്യം (${v}) അടിസ്ഥാനമായി ഉപയോഗിക്കുന്നു; തുടർച്ചയായ വർദ്ധനവോ കുറവോ അനുമാനിക്കുന്നില്ല.`,
    },
  };

  function getExplanationText(data, langCode) {
    const dict = EXPLANATION_TEMPLATES[langCode] || EXPLANATION_TEMPLATES.en;
    const fcMap = Object.fromEntries((data.forecast || []).map((d) => [d.year, d.value]));
    const forecast2027 = fcMap[2027] !== undefined ? fcMap[2027].toLocaleString("en-IN") : "N/A";
    const hist = data.historical || [];
    const lastActual = hist.length ? hist[hist.length - 1].value.toLocaleString("en-IN") : "N/A";

    const modelLower = String(data.selected_model || "").toLowerCase();
    if (modelLower.includes("damped drift")) {
      return dict.dampedDrift(forecast2027);
    }
    if (modelLower.includes("log-drift")) {
      return dict.logDrift(forecast2027);
    }
    return dict.naive(lastActual);
  }

  function renderForecastExplanation(data) {
    const panel = document.getElementById("forecast-explanation-panel");
    const textEl = document.getElementById("forecast-explanation-text");
    const nativeBtn = document.getElementById("lang-btn-native");
    const enBtn = document.getElementById("lang-btn-en");
    if (!panel || !textEl || !nativeBtn || !enBtn) return;

    const langInfo = LOCATION_LANGUAGES[data.location] || { code: "en", label: "English" };
    const hasNative = langInfo.code !== "en";

    const setLang = (useEnglish) => {
      const code = useEnglish ? "en" : langInfo.code;
      textEl.textContent = getExplanationText(data, code);
      nativeBtn.classList.toggle("active", !useEnglish && hasNative);
      enBtn.classList.toggle("active", useEnglish || !hasNative);
    };

    if (hasNative) {
      nativeBtn.textContent = langInfo.label;
      nativeBtn.hidden = false;
      nativeBtn.onclick = () => setLang(false);
      enBtn.onclick = () => setLang(true);
      setLang(false);
    } else {
      nativeBtn.hidden = true;
      enBtn.onclick = () => setLang(true);
      setLang(true);
    }

    panel.hidden = false;
  }

  function populateMetrics(data) {
    const fcMap = Object.fromEntries((data.forecast || []).map((d) => [d.year, d.value]));
    document.getElementById("val-2025").textContent =
      fcMap[2025] !== undefined ? fcMap[2025].toLocaleString("en-IN") : "N/A";
    document.getElementById("val-2026").textContent =
      fcMap[2026] !== undefined ? fcMap[2026].toLocaleString("en-IN") : "N/A";
    document.getElementById("val-2027").textContent =
      fcMap[2027] !== undefined ? fcMap[2027].toLocaleString("en-IN") : "N/A";

    const m = data.metrics || {};
    document.getElementById("val-wape-recent").textContent =
      m.recent_5_year_WAPE_percent !== null && m.recent_5_year_WAPE_percent !== undefined
        ? `${m.recent_5_year_WAPE_percent.toFixed(2)}%`
        : "N/A";
    document.getElementById("val-wape-full").textContent =
      m.full_period_WAPE_percent !== null && m.full_period_WAPE_percent !== undefined
        ? `${m.full_period_WAPE_percent.toFixed(2)}%`
        : "N/A";

    const histCount = (data.historical || []).length;
    const histRange = histCount
      ? `${data.historical[0].year}–${data.historical[histCount - 1].year} (${histCount} years)`
      : "No historical records";
    const statusText = m.selection_status || "Model selection metadata unavailable";
    const testYearsText =
      m.test_years !== null && m.test_years !== undefined
        ? `Evaluated over ${m.test_years} test years`
        : "Test-year count unavailable";

    document.getElementById("caveat-banner").textContent =
      `Historical coverage: ${histRange}. ${statusText} (${testYearsText}). WAPE measures forecast error (lower is better), not accuracy.`;
  }

  function createSvgEl(tag, attrs = {}) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    Object.entries(attrs).forEach(([k, v]) => el.setAttribute(k, String(v)));
    return el;
  }

  function formatCompact(val) {
    if (val === 0) return "0";
    if (val >= 1000) return `${(val / 1000).toFixed(val % 1000 === 0 ? 0 : 1)}k`;
    return String(val);
  }

  function getNiceCeiling(maxVal) {
    if (maxVal <= 0) return 10;
    const magnitude = Math.pow(10, Math.floor(Math.log10(maxVal)));
    const step = magnitude / 2;
    return Math.ceil((maxVal * 1.1) / step) * step;
  }

  function renderGraphA(data) {
    const svg = document.getElementById("chart-historical-forecast");
    const tooltip = document.getElementById("tooltip-a");
    const wrapper = document.getElementById("chart-wrapper-a");
    const emptyEl = document.getElementById("graph-a-empty");
    svg.innerHTML = "";

    const historical = data.historical || [];
    const forecast = data.forecast || [];

    if (!historical.length) {
      wrapper.hidden = true;
      emptyEl.hidden = false;
      return;
    }

    emptyEl.hidden = true;
    wrapper.hidden = false;

    const allPoints = [
      ...historical.map((d) => ({ ...d, type: "historical" })),
      ...forecast.map((d) => ({ ...d, type: "forecast" })),
    ];

    const width = 920;
    const height = 400;
    const margin = { top: 34, right: 32, bottom: 50, left: 70 };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;

    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const minYear = allPoints[0].year;
    const maxYear = allPoints[allPoints.length - 1].year;
    const maxVal = Math.max(...allPoints.map((d) => d.value));
    const yCeiling = getNiceCeiling(maxVal);

    const xScale = (year) =>
      margin.left + ((year - minYear) / Math.max(maxYear - minYear, 1)) * plotW;
    const yScale = (val) =>
      margin.top + plotH - (val / yCeiling) * plotH;

    const defs = createSvgEl("defs");
    const grad = createSvgEl("linearGradient", {
      id: "histAreaGrad",
      x1: "0",
      y1: "0",
      x2: "0",
      y2: "1",
    });
    grad.appendChild(createSvgEl("stop", { offset: "0%", "stop-color": "#38bdf8", "stop-opacity": "0.24" }));
    grad.appendChild(createSvgEl("stop", { offset: "100%", "stop-color": "#38bdf8", "stop-opacity": "0.0" }));
    defs.appendChild(grad);
    svg.appendChild(defs);

    const forecastStartYear = forecast[0].year;
    const forecastStartX = xScale(forecastStartYear);
    const forecastEndX = xScale(maxYear);

    svg.appendChild(
      createSvgEl("rect", {
        x: forecastStartX,
        y: margin.top,
        width: Math.max(forecastEndX - forecastStartX, 12),
        height: plotH,
        fill: "rgba(245, 158, 11, 0.08)",
      })
    );

    const yTicks = 5;
    for (let i = 0; i <= yTicks; i += 1) {
      const tickVal = (yCeiling / yTicks) * i;
      const y = yScale(tickVal);
      svg.appendChild(
        createSvgEl("line", {
          x1: margin.left,
          y1: y,
          x2: width - margin.right,
          y2: y,
          stroke: "rgba(148, 163, 184, 0.14)",
          "stroke-width": 1,
        })
      );

      const label = createSvgEl("text", {
        x: margin.left - 12,
        y: y + 4,
        "text-anchor": "end",
        fill: "#94a3b8",
        "font-size": 12,
      });
      label.textContent = formatCompact(Math.round(tickVal));
      svg.appendChild(label);
    }

    allPoints.forEach((pt) => {
      const isForecast = pt.type === "forecast";
      const showLabel =
        isForecast ||
        pt.year === minYear ||
        pt.year === historical[historical.length - 1].year ||
        pt.year % 3 === 0;
      if (!showLabel) return;

      const tickLabel = createSvgEl("text", {
        x: xScale(pt.year),
        y: height - margin.bottom + 24,
        "text-anchor": "middle",
        fill: isForecast ? "#fbbf24" : "#94a3b8",
        "font-size": 12,
        "font-weight": isForecast ? "600" : "400",
      });
      tickLabel.textContent = String(pt.year);
      svg.appendChild(tickLabel);
    });

    svg.appendChild(
      createSvgEl("line", {
        x1: forecastStartX,
        y1: margin.top,
        x2: forecastStartX,
        y2: margin.top + plotH,
        stroke: "rgba(245, 158, 11, 0.65)",
        "stroke-width": 1.5,
        "stroke-dasharray": "4 4",
      })
    );

    const markerText = createSvgEl("text", {
      x: forecastStartX - 6,
      y: margin.top - 10,
      "text-anchor": "end",
      fill: "#fbbf24",
      "font-size": 12,
      "font-weight": "600",
    });
    markerText.textContent = `Forecast Begins (${forecastStartYear})`;
    svg.appendChild(markerText);

    const histCoords = historical.map((d) => ({ x: xScale(d.year), y: yScale(d.value) }));
    const areaPath =
      `M ${histCoords[0].x} ${margin.top + plotH} ` +
      histCoords.map((p) => `L ${p.x} ${p.y}`).join(" ") +
      ` L ${histCoords[histCoords.length - 1].x} ${margin.top + plotH} Z`;
    svg.appendChild(createSvgEl("path", { d: areaPath, fill: "url(#histAreaGrad)" }));

    const histLinePath = histCoords
      .map((p, idx) => `${idx === 0 ? "M" : "L"} ${p.x} ${p.y}`)
      .join(" ");
    svg.appendChild(
      createSvgEl("path", {
        d: histLinePath,
        fill: "none",
        stroke: "#38bdf8",
        "stroke-width": 2.8,
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
    );

    const lastHist = historical[historical.length - 1];
    const forecastCoords = [lastHist, ...forecast].map((d) => ({
      x: xScale(d.year),
      y: yScale(d.value),
    }));
    const forecastLinePath = forecastCoords
      .map((p, idx) => `${idx === 0 ? "M" : "L"} ${p.x} ${p.y}`)
      .join(" ");

    svg.appendChild(
      createSvgEl("path", {
        d: forecastLinePath,
        fill: "none",
        stroke: "#f59e0b",
        "stroke-width": 2.8,
        "stroke-dasharray": "7 6",
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
    );

    allPoints.forEach((pt) => {
      const cx = xScale(pt.year);
      const cy = yScale(pt.value);
      const isForecast = pt.type === "forecast";

      const dot = createSvgEl("circle", {
        cx,
        cy,
        r: isForecast ? 5 : 3.5,
        fill: isForecast ? "#f59e0b" : "#38bdf8",
        stroke: "#0b1324",
        "stroke-width": 2,
        style: "cursor: pointer;",
      });

      dot.addEventListener("mouseenter", () => {
        dot.setAttribute("r", "6.5");
        tooltip.innerHTML = `
          <div class="tt-year">${pt.year} &bull; ${isForecast ? "Forecast" : "Historical"}</div>
          <div class="tt-val ${isForecast ? "is-forecast" : ""}">${pt.value.toLocaleString("en-IN")} cases</div>
        `;
        tooltip.hidden = false;
        const rect = wrapper.getBoundingClientRect();
        tooltip.style.left = `${Math.min((cx / width) * rect.width + 12, rect.width - 170)}px`;
        tooltip.style.top = `${Math.max((cy / height) * rect.height - 50, 8)}px`;
      });

      dot.addEventListener("mouseleave", () => {
        dot.setAttribute("r", isForecast ? "5" : "3.5");
        tooltip.hidden = true;
      });

      svg.appendChild(dot);
    });
  }

  function renderGraphB(data) {
    const svg = document.getElementById("chart-forecast-zoom");
    const tooltip = document.getElementById("tooltip-b");
    const wrapper = document.getElementById("chart-wrapper-b");
    svg.innerHTML = "";

    const forecast = data.forecast || [];
    if (!forecast.length) return;

    const width = 920;
    const height = 300;
    const margin = { top: 36, right: 80, bottom: 48, left: 80 };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;

    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const values = forecast.map((d) => d.value);
    const minVal = Math.min(...values);
    const maxVal = Math.max(...values);
    const pad = Math.max((maxVal - minVal) * 0.35, maxVal * 0.12, 10);
    const yMin = Math.max(0, Math.floor(minVal - pad));
    const yMax = Math.ceil(maxVal + pad);

    const xScale = (idx) =>
      margin.left + (idx / Math.max(forecast.length - 1, 1)) * plotW;
    const yScale = (val) =>
      margin.top + plotH - ((val - yMin) / Math.max(yMax - yMin, 1)) * plotH;

    const yTicks = 4;
    for (let i = 0; i <= yTicks; i += 1) {
      const tickVal = yMin + ((yMax - yMin) / yTicks) * i;
      const y = yScale(tickVal);
      svg.appendChild(
        createSvgEl("line", {
          x1: margin.left,
          y1: y,
          x2: width - margin.right,
          y2: y,
          stroke: "rgba(148, 163, 184, 0.14)",
          "stroke-width": 1,
        })
      );

      const label = createSvgEl("text", {
        x: margin.left - 12,
        y: y + 4,
        "text-anchor": "end",
        fill: "#94a3b8",
        "font-size": 12,
      });
      label.textContent = formatCompact(Math.round(tickVal));
      svg.appendChild(label);
    }

    const coords = forecast.map((d, idx) => ({ x: xScale(idx), y: yScale(d.value), ...d }));
    const linePath = coords
      .map((p, idx) => `${idx === 0 ? "M" : "L"} ${p.x} ${p.y}`)
      .join(" ");

    svg.appendChild(
      createSvgEl("path", {
        d: linePath,
        fill: "none",
        stroke: "#f59e0b",
        "stroke-width": 3,
        "stroke-dasharray": "8 6",
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
    );

    coords.forEach((pt) => {
      const yearLabel = createSvgEl("text", {
        x: pt.x,
        y: height - margin.bottom + 24,
        "text-anchor": "middle",
        fill: "#fbbf24",
        "font-size": 13,
        "font-weight": "600",
      });
      yearLabel.textContent = String(pt.year);
      svg.appendChild(yearLabel);

      const valLabel = createSvgEl("text", {
        x: pt.x,
        y: pt.y - 14,
        "text-anchor": "middle",
        fill: "#eef4ff",
        "font-size": 13,
        "font-weight": "700",
      });
      valLabel.textContent = pt.value.toLocaleString("en-IN");
      svg.appendChild(valLabel);

      const dot = createSvgEl("circle", {
        cx: pt.x,
        cy: pt.y,
        r: 6,
        fill: "#f59e0b",
        stroke: "#0b1324",
        "stroke-width": 2.5,
        style: "cursor: pointer;",
      });

      dot.addEventListener("mouseenter", () => {
        dot.setAttribute("r", "8");
        tooltip.innerHTML = `
          <div class="tt-year">${pt.year} &bull; Forecast</div>
          <div class="tt-val is-forecast">${pt.value.toLocaleString("en-IN")} cases</div>
        `;
        tooltip.hidden = false;
        const rect = wrapper.getBoundingClientRect();
        tooltip.style.left = `${Math.min((pt.x / width) * rect.width + 12, rect.width - 170)}px`;
        tooltip.style.top = `${Math.max((pt.y / height) * rect.height - 50, 8)}px`;
      });

      dot.addEventListener("mouseleave", () => {
        dot.setAttribute("r", "6");
        tooltip.hidden = true;
      });

      svg.appendChild(dot);
    });
  }

  async function loadSubcatLocations() {
    try {
      const response = await fetch("/api/subcategories/locations");
      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      const locs = data.locations || [];
      subcatLocationSelect.innerHTML = "";
      locs.forEach((item) => {
        const opt = document.createElement("option");
        opt.value = item.location;
        opt.textContent = `${item.location} (${item.subcategory_count})`;
        subcatLocationSelect.appendChild(opt);
      });

      subcatLocationsLoaded = true;
      if (locs.length) {
        loadSubcatForecasts(locs[0].location);
      } else {
        subcatStatus.textContent = "No subcategory locations available.";
      }
    } catch (err) {
      subcatStatus.textContent = `Failed to load subcategory locations: ${err.message}`;
      subcatStatus.classList.add("error");
    }
  }

  async function loadSubcatForecasts(locationName) {
    subcatLayout.hidden = true;
    subcatStatus.classList.remove("error");
    subcatStatus.textContent = `Loading subcategories for ${locationName}…`;
    subcatStatus.hidden = false;

    try {
      const response = await fetch(`/api/subcategories/forecast/${encodeURIComponent(locationName)}`);
      const data = await response.json();
      if (!response.ok || data.error) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      currentSubcategories = data.subcategories || [];
      renderSubcatList(currentSubcategories);
      if (currentSubcategories.length) {
        selectSubcategory(0);
        subcatStatus.hidden = true;
        subcatLayout.hidden = false;
      } else {
        subcatStatus.textContent = `No subcategories found for ${locationName}.`;
      }
    } catch (err) {
      subcatStatus.textContent = `Failed to load subcategory forecasts: ${err.message}`;
      subcatStatus.classList.add("error");
    }
  }

  const ABOUT_CRIME = {
    "ATMs": "ATM-related cybercrime involves unauthorized cash withdrawals or account tampering carried out through compromised ATM cards, skimming devices, or PIN theft. Attackers may install hidden card readers or cameras at cash machines, or misuse stolen card details to drain funds.",
    "Cheating by personation by using computer resource (Sec.66D)": "This category covers online impersonation scams where someone pretends to be another person, bank official, government agent, or trusted company using a phone, email, or social media account. The goal is usually to trick victims into sending money or sharing sensitive information.",
    "Computer Related Offences (Sec.66)-Offences other than Ransomware": "This includes unauthorized access to computers, networks, or digital accounts, as well as data theft, tampering, or spreading malicious software other than ransomware. Incidents often involve hacking into systems or misusing login credentials without permission.",
    "Computer Related Offences (Sec.66)-Ransomware": "Ransomware is malicious software that locks or encrypts a victim's files or computer systems so they cannot be accessed. Attackers typically demand a ransom payment in exchange for a decryption key or a promise not to leak stolen data.",
    "Debit Card/Credit Card": "Debit and credit card fraud involves unauthorized purchases, online transactions, or cloning using stolen card numbers, CVV codes, or magnetic-stripe data. Card details are often obtained through phishing links, compromised merchant terminals, or data leaks.",
    "Dishonestly receiving stolen computer resource or communication device (Sec.66B)": "This offence involves knowingly buying, keeping, or using a stolen smartphone, laptop, SIM card, or other digital device. Such stolen hardware is frequently resold or used to carry out further cybercrimes while hiding the offender's identity.",
    "Identity Theft (Sec.66C)": "Identity theft occurs when someone fraudulently uses another person's electronic signature, password, Aadhaar/PAN details, or other unique digital identifiers. Offenders use these stolen credentials to open accounts, take loans, or impersonate the victim online.",
    "OTP Frauds": "OTP (One-Time Password) fraud happens when scammers trick a victim into sharing the temporary verification code sent to their phone. Using social engineering—such as fake KYC updates, prize claims, or urgent bank calls—attackers use the OTP to approve unauthorized transfers.",
    "Online Banking Fraud": "Online banking fraud refers to unauthorized transfers or account takeovers through internet banking portals or mobile banking apps. It commonly stems from phishing websites, fake customer-care numbers, or malware that captures login credentials.",
    "Violation of Privacy (Sec.66E)": "Violation of privacy involves intentionally capturing, publishing, or sharing private images or videos of a person without their consent. This includes hidden-camera recordings or non-consensual distribution of intimate media over messaging apps or websites.",
  };

  function renderSubcatList(subcategories) {
    subcatList.innerHTML = "";
    subcategories.forEach((sub, idx) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "subcat-item";
      btn.dataset.index = String(idx);
      btn.innerHTML = `<div class="subcat-item-name">${sub.readable_name}</div>`;
      btn.addEventListener("click", () => selectSubcategory(idx));
      subcatList.appendChild(btn);
    });
  }

  function selectSubcategory(index) {
    const sub = currentSubcategories[index];
    if (!sub) return;

    subcatList.querySelectorAll(".subcat-item").forEach((el, idx) => {
      el.classList.toggle("active", idx === index);
    });

    document.getElementById("subcat-parent-type").textContent = sub.parent_crime_type || "Subcategory";
    document.getElementById("subcat-readable-title").textContent = sub.readable_name;
    document.getElementById("subcat-original-name").textContent = `Original category: ${sub.category}`;
    document.getElementById("subcat-model-badge").textContent = `Model: ${sub.selected_model || "Unavailable"}`;
    const confBadge = document.getElementById("subcat-conf-badge");
    confBadge.textContent = `Confidence: ${sub.confidence}`;
    confBadge.classList.remove("conf-high", "conf-moderate", "conf-low");
    const confNorm = String(sub.confidence || "").trim().toLowerCase();
    if (confNorm === "high") confBadge.classList.add("conf-high");
    else if (confNorm === "moderate" || confNorm === "medium") confBadge.classList.add("conf-moderate");
    else if (confNorm === "low") confBadge.classList.add("conf-low");

    const zeroBadge = document.getElementById("subcat-zero-badge");
    const zeroWarning = document.getElementById("subcat-zero-warning");
    zeroBadge.hidden = !sub.zero_history;
    zeroWarning.hidden = !sub.zero_history;

    const fcMap = Object.fromEntries((sub.forecasts || []).map((d) => [d.year, d.value]));
    document.getElementById("subcat-val-2024").textContent =
      fcMap[2024] !== undefined ? fcMap[2024].toLocaleString("en-IN") : "Unavailable";
    document.getElementById("subcat-val-2025").textContent =
      fcMap[2025] !== undefined ? fcMap[2025].toLocaleString("en-IN") : "Unavailable";
    document.getElementById("subcat-val-2026").textContent =
      fcMap[2026] !== undefined ? fcMap[2026].toLocaleString("en-IN") : "Unavailable";

    const m = sub.metrics || {};
    document.getElementById("subcat-wape").textContent =
      m.wape !== null && m.wape !== undefined ? `${m.wape.toFixed(2)}%` : "Unavailable";
    document.getElementById("subcat-mae").textContent =
      m.mae !== null && m.mae !== undefined ? m.mae.toFixed(2) : "Unavailable";

    const dampingText =
      sub.damping_factor !== null && sub.damping_factor !== undefined
        ? `Damping factor: ${sub.damping_factor}`
        : "Damping factor: Not applicable";
    const obsText =
      m.observations !== null && m.observations !== undefined
        ? `Observations: ${m.observations}`
        : "Observations: Unavailable";
    const originsText =
      sub.backtest_origins !== null && sub.backtest_origins !== undefined
        ? `Backtest origins: ${sub.backtest_origins}`
        : "Backtest origins: Unavailable";

    document.getElementById("subcat-meta-banner").textContent =
      `${dampingText} • ${obsText} • ${originsText}. WAPE and MAE measure forecast error (lower is better).`;

    document.getElementById("subcat-about-text").textContent =
      ABOUT_CRIME[sub.category] || "Description unavailable for this crime category.";

    renderSubcatChart(sub.forecasts || []);
  }

  function renderSubcatChart(forecast) {
    const svg = document.getElementById("chart-subcat-zoom");
    const tooltip = document.getElementById("tooltip-subcat");
    const wrapper = document.getElementById("chart-wrapper-subcat");
    svg.innerHTML = "";
    if (!forecast.length) return;

    const width = 920;
    const height = 290;
    const margin = { top: 36, right: 80, bottom: 48, left: 80 };
    const plotW = width - margin.left - margin.right;
    const plotH = height - margin.top - margin.bottom;

    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const values = forecast.map((d) => d.value);
    const minVal = Math.min(...values);
    const maxVal = Math.max(...values);
    const pad = Math.max((maxVal - minVal) * 0.35, maxVal * 0.12, 10);
    const yMin = Math.max(0, Math.floor(minVal - pad));
    const yMax = Math.ceil(maxVal + pad);

    const xScale = (idx) =>
      margin.left + (idx / Math.max(forecast.length - 1, 1)) * plotW;
    const yScale = (val) =>
      margin.top + plotH - ((val - yMin) / Math.max(yMax - yMin, 1)) * plotH;

    const yTicks = 4;
    for (let i = 0; i <= yTicks; i += 1) {
      const tickVal = yMin + ((yMax - yMin) / yTicks) * i;
      const y = yScale(tickVal);
      svg.appendChild(
        createSvgEl("line", {
          x1: margin.left,
          y1: y,
          x2: width - margin.right,
          y2: y,
          stroke: "rgba(148, 163, 184, 0.14)",
          "stroke-width": 1,
        })
      );

      const label = createSvgEl("text", {
        x: margin.left - 12,
        y: y + 4,
        "text-anchor": "end",
        fill: "#94a3b8",
        "font-size": 12,
      });
      label.textContent = formatCompact(Math.round(tickVal));
      svg.appendChild(label);
    }

    const coords = forecast.map((d, idx) => ({ x: xScale(idx), y: yScale(d.value), ...d }));
    const linePath = coords
      .map((p, idx) => `${idx === 0 ? "M" : "L"} ${p.x} ${p.y}`)
      .join(" ");

    svg.appendChild(
      createSvgEl("path", {
        d: linePath,
        fill: "none",
        stroke: "#f59e0b",
        "stroke-width": 3,
        "stroke-dasharray": "8 6",
        "stroke-linejoin": "round",
        "stroke-linecap": "round",
      })
    );

    coords.forEach((pt) => {
      const yearLabel = createSvgEl("text", {
        x: pt.x,
        y: height - margin.bottom + 24,
        "text-anchor": "middle",
        fill: "#fbbf24",
        "font-size": 13,
        "font-weight": "600",
      });
      yearLabel.textContent = String(pt.year);
      svg.appendChild(yearLabel);

      const valLabel = createSvgEl("text", {
        x: pt.x,
        y: pt.y - 14,
        "text-anchor": "middle",
        fill: "#eef4ff",
        "font-size": 13,
        "font-weight": "700",
      });
      valLabel.textContent = pt.value.toLocaleString("en-IN");
      svg.appendChild(valLabel);

      const dot = createSvgEl("circle", {
        cx: pt.x,
        cy: pt.y,
        r: 6,
        fill: "#f59e0b",
        stroke: "#0b1324",
        "stroke-width": 2.5,
        style: "cursor: pointer;",
      });

      dot.addEventListener("mouseenter", () => {
        dot.setAttribute("r", "8");
        tooltip.innerHTML = `
          <div class="tt-year">${pt.year} &bull; Forecast</div>
          <div class="tt-val is-forecast">${pt.value.toLocaleString("en-IN")} cases</div>
        `;
        tooltip.hidden = false;
        const rect = wrapper.getBoundingClientRect();
        tooltip.style.left = `${Math.min((pt.x / width) * rect.width + 12, rect.width - 170)}px`;
        tooltip.style.top = `${Math.max((pt.y / height) * rect.height - 50, 8)}px`;
      });

      dot.addEventListener("mouseleave", () => {
        dot.setAttribute("r", "6");
        tooltip.hidden = true;
      });

      svg.appendChild(dot);
    });
  }

  async function loadNews() {
    const statusEl = document.getElementById("news-status");
    const gridEl = document.getElementById("news-grid");
    const countEl = document.getElementById("news-count-badge");
    const filtersEl = document.getElementById("news-filters");

    try {
      const response = await fetch("/api/news");
      const data = await response.json();
      if (!response.ok || !Array.isArray(data)) {
        throw new Error(data.error || `HTTP ${response.status}`);
      }

      allNewsArticles = data;
      newsLoaded = true;
      statusEl.hidden = true;
      gridEl.hidden = false;
      countEl.textContent = `${allNewsArticles.length} Articles`;
      countEl.hidden = false;

      const categories = ["All", ...new Set(allNewsArticles.flatMap((a) => a.category || []))];
      filtersEl.innerHTML = "";
      categories.forEach((cat) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `news-filter-btn${cat === activeNewsCategory ? " active" : ""}`;
        btn.textContent = cat;
        btn.addEventListener("click", () => {
          activeNewsCategory = cat;
          filtersEl.querySelectorAll(".news-filter-btn").forEach((b) => {
            b.classList.toggle("active", b.textContent === cat);
          });
          renderNewsCards();
        });
        filtersEl.appendChild(btn);
      });

      renderNewsCards();
    } catch (err) {
      statusEl.textContent = `Failed to load news: ${err.message}`;
      statusEl.classList.add("error");
    }
  }

  function renderNewsCards() {
    const gridEl = document.getElementById("news-grid");
    const filtered =
      activeNewsCategory === "All"
        ? allNewsArticles
        : allNewsArticles.filter((a) => (a.category || []).includes(activeNewsCategory));

    gridEl.innerHTML = "";
    filtered.forEach((article) => {
      const card = document.createElement("article");
      card.className = "news-card";
      const dateStr = article.published_date
        ? new Date(article.published_date).toLocaleDateString("en-IN", {
            day: "numeric",
            month: "short",
            year: "numeric",
          })
        : "";
      const tagsHtml = (article.category || [])
        .map((c) => `<span class="news-tag">${c}</span>`)
        .join("");
      const imgSrc = article.image || "/static/images/news-fallback.svg";

      card.innerHTML = `
        <div class="news-thumb-wrap">
          <img class="news-thumb" src="${imgSrc}" alt="" loading="lazy" onerror="this.onerror=null;this.src='/static/images/news-fallback.svg';" />
        </div>
        <div class="news-card-body">
          <div>
            <div class="news-card-meta">
              <span class="news-source">${article.source || ""}</span>
              <span>${dateStr}</span>
            </div>
            <h2 class="news-title">
              <a href="${article.link}" target="_blank" rel="noopener noreferrer">${article.title}</a>
            </h2>
          </div>
          <p class="news-summary">${article.summary || ""}</p>
          <div class="news-tags">${tagsHtml}</div>
        </div>
      `;
      gridEl.appendChild(card);
    });
  }

  // Phase 7: Spot the Scam Interactive Challenge
  const SCENARIOS = [
    {
      medium: "SMS",
      isWhatsApp: false,
      sender: "SBI-KYC",
      timestamp: "Today · 10:42 AM",
      message: "Dear Customer, your SBI account will be blocked today due to incomplete KYC. Update your PAN details immediately to avoid account suspension.\n\nhttps://sbi-kyc-update.example",
      correct: "SCAM",
      explanation: "Banks do not ask customers to update sensitive information through suspicious links sent in unsolicited messages. The urgency and threat of account suspension are major warning signs.",
      warningsLabel: "Warning signs:",
      warnings: [
        "Creates panic with an immediate deadline.",
        "Requests sensitive banking information.",
        "Uses a suspicious external link.",
      ],
    },
    {
      medium: "WhatsApp",
      isWhatsApp: true,
      sender: "Delivery Support",
      timestamp: "Today · 11:18 AM",
      message: "Your parcel is on hold due to an incomplete address. Pay ₹25 redelivery charges to receive your package today.\n\nPlease confirm your details and make the payment using this link:\n\nhttps://parcel-redelivery.example",
      correct: "SCAM",
      explanation: "Fraudsters impersonate courier companies and use small payment requests to trick people into opening malicious links or entering card and UPI details.",
      warningsLabel: "Warning signs:",
      warnings: [
        "Unexpected delivery problem.",
        "Small payment used to make the request seem harmless.",
        "Unverified payment link.",
      ],
    },
    {
      medium: "WhatsApp",
      isWhatsApp: true,
      sender: "Buyer – Rahul",
      timestamp: "Today · 12:05 PM",
      message: "Hi, I've sent you ₹3,500 for the item. Please approve the payment request on your UPI app to receive the money. It may show as a collect request, just enter your UPI PIN to confirm.",
      correct: "SCAM",
      explanation: "A UPI collect request asks you to authorise a payment, not receive one. Entering your UPI PIN to approve it can send money from your account.",
      warningsLabel: "Warning signs:",
      warnings: [
        "Claims that money has already been sent.",
        "Asks you to approve a collect request.",
        "Requests your UPI PIN.",
      ],
    },
    {
      medium: "Email / WhatsApp",
      isWhatsApp: true,
      sender: "College Placement Cell",
      timestamp: "Today · 2:15 PM",
      message: "Your application for the summer internship programme has been shortlisted. Please check the official college placement portal using your usual login credentials to view the interview schedule.\n\nNo payment is required. Contact the placement office if you need assistance.",
      correct: "NOT A SCAM",
      explanation: "This is a plausible legitimate communication. It directs the student to a known official portal, doesn't request money or sensitive information through a message link, and provides a way to verify the announcement.",
      warningsLabel: "Positive indicators:",
      warnings: [
        "Expected communication from a known institution.",
        "Directs users to their established portal.",
        "No suspicious payment or credential request.",
      ],
    },
    {
      medium: "WhatsApp / Video Call",
      isWhatsApp: true,
      sender: "Cyber Crime Officer",
      timestamp: "Today · 4:30 PM",
      message: "Your Aadhaar details have been linked to an illegal financial transaction. A case has been registered against you.\n\nYou must remain on this video call and transfer ₹48,000 to a verification account immediately to avoid arrest.",
      correct: "SCAM",
      explanation: "Scammers impersonate police or government officials, threaten arrest and use intimidation to pressure victims into transferring money. There is no legitimate process of paying money to avoid a so-called digital arrest.",
      warningsLabel: "Warning signs:",
      warnings: [
        "Threats of immediate arrest.",
        "Demands payment to a personal or verification account.",
        "Pressures the victim to remain on a video call.",
      ],
    },
  ];

  const spotModal = document.getElementById("spot-scam-modal");
  const openSpotBtn = document.getElementById("open-spot-scam");
  const closeSpotBtn = document.getElementById("spot-modal-close");
  const spotGameBody = document.getElementById("spot-game-body");
  const spotScoreCard = document.getElementById("spot-score-card");
  const spotProgress = document.getElementById("spot-progress");
  const spotMsgCard = document.getElementById("spot-message-card");
  const spotBtnScam = document.getElementById("spot-btn-scam");
  const spotBtnSafe = document.getElementById("spot-btn-safe");
  const spotFeedback = document.getElementById("spot-feedback");
  const spotNextBtn = document.getElementById("spot-next-btn");
  const spotRestartBtn = document.getElementById("spot-restart-btn");

  let spotIndex = 0;
  let spotScore = 0;
  let spotAnswered = false;
  let spotCompleted = false;

  if (openSpotBtn && spotModal) {
    openSpotBtn.addEventListener("click", () => {
      spotModal.hidden = false;
      if (spotCompleted) {
        renderSpotScore();
      } else if (!spotAnswered) {
        renderSpotScenario();
      }
    });

    closeSpotBtn.addEventListener("click", () => {
      spotModal.hidden = true;
    });

    spotBtnScam.addEventListener("click", () => handleSpotAnswer("SCAM"));
    spotBtnSafe.addEventListener("click", () => handleSpotAnswer("NOT A SCAM"));

    spotNextBtn.addEventListener("click", () => {
      if (spotIndex < SCENARIOS.length - 1) {
        spotIndex += 1;
        spotAnswered = false;
        renderSpotScenario();
      } else {
        spotCompleted = true;
        renderSpotScore();
      }
    });

    spotRestartBtn.addEventListener("click", () => {
      spotIndex = 0;
      spotScore = 0;
      spotAnswered = false;
      spotCompleted = false;
      renderSpotScenario();
    });
  }

  function renderSpotScenario() {
    const s = SCENARIOS[spotIndex];
    spotGameBody.hidden = false;
    spotScoreCard.hidden = true;
    spotProgress.textContent = `${spotIndex + 1}/${SCENARIOS.length}`;

    const initial = s.sender.charAt(0).toUpperCase();
    spotMsgCard.innerHTML = `
      <div class="${s.isWhatsApp ? "msg-card-wa" : "msg-card-sms"}">
        <div class="msg-header">
          <div class="msg-sender-wrap">
            <div class="msg-avatar" aria-hidden="true">${initial}</div>
            <div>
              <div class="msg-sender">${s.sender}</div>
              <div class="msg-medium">${s.medium}</div>
            </div>
          </div>
          <span class="msg-time">${s.timestamp}</span>
        </div>
        <div class="msg-bubble">${s.message}</div>
      </div>
    `;

    spotBtnScam.disabled = false;
    spotBtnSafe.disabled = false;
    spotBtnScam.classList.remove("is-selected");
    spotBtnSafe.classList.remove("is-selected");
    spotFeedback.hidden = true;
  }

  function handleSpotAnswer(choice) {
    if (spotAnswered) return;
    spotAnswered = true;

    const s = SCENARIOS[spotIndex];
    const isCorrect = choice === s.correct;
    if (isCorrect) spotScore += 1;

    const msgCardInner = spotMsgCard.firstElementChild;
    if (msgCardInner && !isCorrect) {
      msgCardInner.classList.add("msg-card-incorrect");
    }

    spotBtnScam.disabled = true;
    spotBtnSafe.disabled = true;
    if (choice === "SCAM") spotBtnScam.classList.add("is-selected");
    else spotBtnSafe.classList.add("is-selected");

    const statusEl = document.getElementById("spot-feedback-status");
    statusEl.textContent = isCorrect
      ? `Correct — This message is ${s.correct}.`
      : `Incorrect — This message is ${s.correct}.`;
    statusEl.className = `spot-feedback-status ${isCorrect ? "is-correct" : "is-incorrect"}`;

    document.getElementById("spot-feedback-explanation").textContent = s.explanation;
    document.getElementById("spot-warnings-label").textContent = s.warningsLabel;
    const listEl = document.getElementById("spot-warnings-list");
    listEl.innerHTML = s.warnings.map((w) => `<li>${w}</li>`).join("");

    spotNextBtn.textContent =
      spotIndex === SCENARIOS.length - 1 ? "View Final Score →" : "Next Scenario →";
    spotFeedback.hidden = false;
  }

  function renderSpotScore() {
    spotGameBody.hidden = true;
    spotScoreCard.hidden = false;
    spotProgress.textContent = `${SCENARIOS.length}/${SCENARIOS.length}`;
    document.getElementById("spot-final-score").textContent = `${spotScore} / ${SCENARIOS.length}`;
    document.getElementById("spot-correct-count").textContent = String(spotScore);
    document.getElementById("spot-incorrect-count").textContent = String(SCENARIOS.length - spotScore);

    let msg = "";
    if (spotScore === 5) msg = "Excellent! You spotted every message.";
    else if (spotScore === 4) msg = "Great job! You're aware of common scam tactics.";
    else if (spotScore === 3) msg = "Not bad, but a few warning signs slipped through.";
    else if (spotScore >= 1) msg = "Be careful. Take time to verify unexpected messages.";
    else msg = "Don't worry. Learning to recognise these signs is the first step.";

    document.getElementById("spot-final-message").textContent = msg;
  }
})();
