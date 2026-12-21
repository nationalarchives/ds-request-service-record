import { test, expect } from "@playwright/test";
import { Paths } from "../lib/constants";
import {
  checkExternalLink,
  clickBackLink,
  clickCancelThisRequest,
  continueFromWeAreGettingTheseRecordsReady,
} from "../lib/step-functions";

test.describe("the 'We are getting these records ready' form", () => {
  test.beforeEach(async ({ page }) => {
    await page.goto(Paths.JOURNEY_START);
    await page.goto(Paths.WE_ARE_GETTING_THESE_RECORDS_READY);
  });

  test("works as expected", async ({ page }) => {
    await continueFromWeAreGettingTheseRecordsReady(page);
  });

  test("checking the external link", async ({ page }) => {
    await checkExternalLink(
      page,
      "Request from the Ministry of Defence",
      "https://www.gov.uk/get-copy-military-records-of-service/apply-for-the-records-of-a-deceased-serviceperson",
    );
  });

  test("clicking the 'Back' link takes the user to 'Which military branch did the person serve in?'", async ({
    page,
  }) => {
    await clickBackLink(
      page,
      Paths.WHICH_MILITARY_BRANCH_DID_THE_PERSON_SERVE_IN,
    );
  });

  test("clicking the 'Back' link on 'Are you sure you want to cancel? page brings the user back'", async ({
    page,
  }) => {
    await clickCancelThisRequest(page, "button");
    await clickBackLink(page, Paths.WE_ARE_GETTING_THESE_RECORDS_READY);
  });

  test("clicking the 'No' link on 'Are you sure you want to cancel? page brings the user back'", async ({
    page,
  }) => {
    await clickCancelThisRequest(page, "button");
    await page.locator("form#cancel-request a").click();
    await expect(page).toHaveURL(Paths.WE_ARE_GETTING_THESE_RECORDS_READY);
  });

  test("the link inviting users to participate in user research is correct", async ({
    page,
  }) => {
    await checkExternalLink(
      page,
      "Register to take part in a research session (opens in new tab)",
      "https://www.smartsurvey.co.uk/t/2ASYVT/",
    );
  });
});
