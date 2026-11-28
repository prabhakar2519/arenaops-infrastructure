<#-- Shared visual content only. Form actions and application URLs live in Keycloak. -->
<#macro logo>
    <img src="${url.resourcesPath}/${properties.arenaLogo!'img/arena-mark.svg'}" alt="" width="40" height="40">
    <span>${msg("arenaBrandName")}</span>
</#macro>
<#macro hero>
    <header id="kc-header" class="arena-hero" aria-labelledby="arena-hero-heading">
        <div class="arena-sports-art" aria-hidden="true">
            <#list ['snooker', 'badminton', 'cricket', 'football', 'basketball', 'tennis'] as sport>
                <svg class="arena-sport arena-sport--${sport}" viewBox="0 0 96 96" focusable="false"><use href="${url.resourcesPath}/img/arena-hero.svg#${sport}" /></svg>
            </#list>
        </div>
        <div class="arena-hero-brand"><@logo /></div>
        <div class="arena-hero-copy">
            <p class="arena-hero-eyebrow">${msg("arenaHeroEyebrow")}</p>
            <h2 id="arena-hero-heading">${msg("arenaHeroHeading")}</h2>
            <p class="arena-hero-subtitle">${msg("arenaHeroSubtitle")}</p>
            <ul class="arena-hero-features" aria-label="${msg('arenaBrandName')}">
                <li><span aria-hidden="true">◷</span>${msg("arenaFeatureSessions")}</li>
                <li><span aria-hidden="true">▦</span>${msg("arenaFeatureFacilities")}</li>
                <li><span aria-hidden="true">◎</span>${msg("arenaFeatureTeam")}</li>
            </ul>
        </div>
        <p class="arena-hero-tagline">${msg("arenaHeroTagline")}</p>
    </header>
</#macro>
<#macro panelBrand>
    <div class="arena-brand"><@logo /></div>
</#macro>
