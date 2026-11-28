<#import "template.ftl" as layout>
<#assign staffSetup = requiredActions?? && requiredActions?seq_contains("ARENA_STAFF_SETUP")>
<@layout.registrationLayout displayMessage=false; section>
    <#if section = "header">
        <#if staffSetup>${msg("arenaStaffSetupTitle")}<#elseif messageHeader??>${kcSanitize(msg(messageHeader))?no_esc}<#else>${kcSanitize(message.summary)?no_esc}</#if>
    <#elseif section = "form">
        <div id="kc-info-message">
            <#if staffSetup>
                <p class="instruction">${msg("arenaStaffSetupIntro")}</p>
                <ul><#list requiredActions as action><li>${kcSanitize(msg("requiredAction." + action))?no_esc}</li></#list></ul>
            <#else>
                <p class="instruction">${kcSanitize(message.summary)?no_esc}<#if requiredActions??><#list requiredActions as action><br>${kcSanitize(msg("requiredAction." + action))?no_esc}</#list></#if></p>
            </#if>
            <#if !skipLink??>
                <#if pageRedirectUri?has_content>
                    <p><a class="arena-action-link" href="${pageRedirectUri}">${kcSanitize(msg("backToApplication"))?no_esc}</a></p>
                <#elseif actionUri?has_content>
                    <p><a class="arena-action-link" href="${actionUri}">${msg(staffSetup?then("arenaStaffSetupContinue", "proceedWithAction"))}</a></p>
                <#elseif (client.baseUrl)?has_content>
                    <p><a class="arena-action-link" href="${client.baseUrl}">${kcSanitize(msg("backToApplication"))?no_esc}</a></p>
                </#if>
            </#if>
        </div>
    </#if>
</@layout.registrationLayout>
