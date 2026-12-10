// PlantAI AgriMap — Google Maps JavaScript API + Places API (New)
let agriMapInstance = null;
let agriMapPlacesLibrary = null;
let agriMapMarkers = [];
let agriMapCenter = null;
let agriMapInitialized = false;

function agriMapNode(id) {
    return document.getElementById(id);
}

function setAgriMapStatus(message, isError = false) {
    const node = agriMapNode("agriMapStatus");
    if (!node) return;
    node.textContent = message;
    node.classList.toggle("is-error", isError);
}

async function loadGoogleMapsScript(apiKey) {
    if (window.google && window.google.maps) return;
    if (window.__plantAiMapsPromise) return window.__plantAiMapsPromise;
    window.__plantAiMapsPromise = new Promise((resolve, reject) => {
        const script = document.createElement("script");
        script.src = "https://maps.googleapis.com/maps/api/js?key=" +
            encodeURIComponent(apiKey) + "&v=weekly&loading=async";
        script.async = true;
        script.defer = true;
        script.onload = resolve;
        script.onerror = () => reject(new Error("Google Maps could not load. Check API key, enabled APIs and referrer restrictions."));
        document.head.appendChild(script);
    });
    return window.__plantAiMapsPromise;
}

async function initializeAgriMap() {
    const canvas = agriMapNode("agriMapCanvas");
    const setup = agriMapNode("agriMapSetup");
    if (!canvas || agriMapInitialized) return;
    setAgriMapStatus("Checking Google Maps configuration...");
    try {
        const response = await fetch("/api/config/maps");
        const config = await response.json();
        if (!response.ok) throw new Error(config.detail || "Could not read Google Maps configuration.");
        if (!config.google_maps_api_key) {
            setup?.classList.remove("hidden");
            setAgriMapStatus("Google Maps API key is not configured yet. Follow the setup steps on the map.");
            return;
        }
        setup?.classList.add("hidden");
        await loadGoogleMapsScript(config.google_maps_api_key);
        const mapsLibrary = await google.maps.importLibrary("maps");
        agriMapPlacesLibrary = await google.maps.importLibrary("places");
        agriMapInstance = new mapsLibrary.Map(canvas, {
            center: { lat: 20.5937, lng: 78.9629 },
            zoom: 5,
            mapTypeId: "roadmap",
            mapTypeControl: true,
            streetViewControl: false,
            fullscreenControl: true,
            clickableIcons: true,
            gestureHandling: "greedy"
        });
        agriMapInitialized = true;
        setAgriMapStatus("Google Maps connected. Use your location or search for a town to discover agricultural services.");
    } catch (error) {
        setup?.classList.remove("hidden");
        setAgriMapStatus(error.message || "Google Maps could not be initialized.", true);
    }
}

function clearAgriMapMarkers() {
    agriMapMarkers.forEach(marker => marker.setMap(null));
    agriMapMarkers = [];
}

function createAgriMapResultCard(place, index) {
    const card = document.createElement("article");
    card.className = "agrimap-result-card";
    const title = document.createElement("h3");
    title.textContent = place.displayName || "Agricultural service";
    const address = document.createElement("p");
    address.textContent = place.formattedAddress || "Address not provided";
    const actions = document.createElement("div");
    actions.className = "agrimap-result-actions";
    const showButton = document.createElement("button");
    showButton.type = "button";
    showButton.textContent = "Show on map";
    showButton.addEventListener("click", () => {
        if (place.location && agriMapInstance) {
            agriMapInstance.panTo(place.location);
            agriMapInstance.setZoom(15);
        }
    });
    const directions = document.createElement("a");
    directions.textContent = "Directions ↗";
    directions.target = "_blank";
    directions.rel = "noopener noreferrer";
    if (place.location) {
        const destination = place.location.lat() + "," + place.location.lng();
        directions.href = "https://www.google.com/maps/dir/?api=1&destination=" +
            encodeURIComponent(destination) + "&destination_place_id=" + encodeURIComponent(place.id || "");
    } else {
        directions.href = place.googleMapsURI || "https://www.google.com/maps";
    }
    actions.append(showButton, directions);
    card.append(title, address, actions);
    return card;
}

async function searchAgriMapPlaces(query) {
    if (!agriMapInitialized || !agriMapPlacesLibrary || !agriMapInstance) {
        setAgriMapStatus("Connect Google Maps first, then search again.", true);
        return;
    }
    if (!agriMapCenter) {
        setAgriMapStatus("Use your location first, or search for a town manually.", true);
        return;
    }
    const resultsNode = agriMapNode("agriMapResults");
    const countNode = agriMapNode("agriMapResultCount");
    resultsNode?.replaceChildren();
    if (countNode) countNode.textContent = "…";
    setAgriMapStatus("Searching nearby for " + query + "...");
    try {
        const response = await agriMapPlacesLibrary.Place.searchByText({
            textQuery: query,
            fields: ["displayName", "location", "formattedAddress", "googleMapsURI", "id", "types"],
            locationBias: { circle: { center: agriMapCenter, radius: 30000 } },
            maxResultCount: 12
        });
        const places = response.places || [];
        clearAgriMapMarkers();
        if (countNode) countNode.textContent = String(places.length);
        if (!places.length) {
            const empty = document.createElement("div");
            empty.className = "agrimap-empty";
            empty.textContent = "No matching places returned. Try a broader search or another area.";
            resultsNode?.appendChild(empty);
            setAgriMapStatus("No results found for " + query + ".");
            return;
        }
        const bounds = new google.maps.LatLngBounds();
        places.forEach((place, index) => {
            if (place.location) {
                const marker = new google.maps.Marker({
                    map: agriMapInstance,
                    position: place.location,
                    title: place.displayName || "Agricultural service",
                    label: String(index + 1)
                });
                agriMapMarkers.push(marker);
                bounds.extend(place.location);
            }
            resultsNode?.appendChild(createAgriMapResultCard(place, index));
        });
        if (places.length === 1 && places[0].location) {
            agriMapInstance.panTo(places[0].location);
            agriMapInstance.setZoom(14);
        } else if (!bounds.isEmpty()) {
            agriMapInstance.fitBounds(bounds, 60);
        }
        setAgriMapStatus("Found " + places.length + " places for " + query + ". Verify details before visiting.");
    } catch (error) {
        console.error("[AGRIMAP] Places search failed:", error);
        setAgriMapStatus("Places search failed. Confirm Places API (New) is enabled and restricted correctly for this key.", true);
        if (countNode) countNode.textContent = "0";
    }
}

function useAgriMapCurrentLocation() {
    if (!navigator.geolocation) {
        setAgriMapStatus("This browser does not support location access.", true);
        return;
    }
    setAgriMapStatus("Requesting your location permission...");
    navigator.geolocation.getCurrentPosition(position => {
        agriMapCenter = { lat: position.coords.latitude, lng: position.coords.longitude };
        agriMapInstance.setCenter(agriMapCenter);
        agriMapInstance.setZoom(13);
        agriMapMarkers.push(new google.maps.Marker({
            map: agriMapInstance,
            position: agriMapCenter,
            title: "Your selected location"
        }));
        setAgriMapStatus("Location set. Choose a category or search for an agricultural service nearby.");
    }, error => {
        const messages = {
            1: "Location permission denied. Allow it in your browser or search for a town.",
            2: "Location could not be determined. Try again or search for a town.",
            3: "Location request timed out. Please try again."
        };
        setAgriMapStatus(messages[error.code] || "Could not access your location.", true);
    }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
}

async function setAgriMapArea() {
    const area = agriMapNode("agriMapArea")?.value.trim();
    if (!area) { setAgriMapStatus("Enter a town, district or address to set the map area.", true); return; }
    if (!agriMapInitialized) await initializeAgriMap();
    if (!agriMapInitialized) return;
    try {
        const geocodingLibrary = await google.maps.importLibrary("geocoding");
        const geocoder = new geocodingLibrary.Geocoder();
        const result = await geocoder.geocode({ address: area });
        if (!result.results?.length) { setAgriMapStatus("Could not locate that area. Try a more specific town or district.", true); return; }
        agriMapCenter = result.results[0].geometry.location;
        agriMapInstance.setCenter(agriMapCenter);
        agriMapInstance.setZoom(11);
        clearAgriMapMarkers();
        agriMapMarkers.push(new google.maps.Marker({ map: agriMapInstance, position: agriMapCenter, title: "Selected search area" }));
        setAgriMapStatus("Map area set to " + area + ". Choose a service category or search nearby.");
    } catch (error) { setAgriMapStatus("Could not set this map area. Check that Geocoding API is enabled.", true); }
}

async function searchAgriMapText() {
    const query = agriMapNode("agriMapSearch")?.value.trim();
    if (!query) { setAgriMapStatus("Enter an agricultural service or place to search.", true); return; }
    if (!agriMapInitialized) await initializeAgriMap();
    if (!agriMapInitialized) return;
    if (!agriMapCenter) { setAgriMapStatus("First enter a town or district under Search area, or use your current location.", true); return; }
    await searchAgriMapPlaces(query);
}

document.addEventListener("DOMContentLoaded", () => {
    agriMapNode("agriMapSearchBtn")?.addEventListener("click", searchAgriMapText);
    agriMapNode("agriMapSetAreaBtn")?.addEventListener("click", setAgriMapArea);
    agriMapNode("agriMapArea")?.addEventListener("keydown", event => { if (event.key === "Enter") setAgriMapArea(); });
    agriMapNode("agriMapSearch")?.addEventListener("keydown", event => {
        if (event.key === "Enter") searchAgriMapText();
    });
    agriMapNode("agriMapLocateBtn")?.addEventListener("click", async () => {
        if (!agriMapInitialized) await initializeAgriMap();
        if (agriMapInitialized) useAgriMapCurrentLocation();
    });
    document.querySelectorAll("[data-agri-query]").forEach(button => {
        button.addEventListener("click", async () => {
            document.querySelectorAll("[data-agri-query]").forEach(item => item.classList.toggle("active", item === button));
            const input = agriMapNode("agriMapSearch");
            if (input) input.value = button.dataset.agriQuery;
            if (!agriMapInitialized) await initializeAgriMap();
            if (agriMapInitialized && !agriMapCenter) {
                setAgriMapStatus("First use your location or search for a town, then choose this category.", true);
                return;
            }
            searchAgriMapPlaces(button.dataset.agriQuery);
        });
    });
});
