# Changelog

## [0.17.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.16.0...v0.17.0) (2027-01-01)


### Features

* **api:** expose tax ID, address and lookup functions to other apps ([b1083ff](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/b1083ff3223a3f0e7de768d9ab986ad9eb6e871f))
* **api:** expose tax ID, address and lookup functions to other apps ([42095bd](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/42095bd79061e89aad412960548ac2fd4fb6e2f5))
* **catalog:** show codes and descriptions once in the lists ([070bc2f](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/070bc2fcbd2b195f824e49b52db3701e09fe4e38))
* **catalog:** show codes and descriptions once in the lists ([93e1139](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/93e11393139a13e841abf7f4b87587ff577fae63))
* **company:** add a Brazilian chart of accounts by activity ([c1edaad](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/c1edaad5c53e83d669165a967c0bc15e941c2a1a))
* **company:** add a Brazilian chart of accounts by activity ([f1869b8](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/f1869b8edee57faa337618cf79edbcc2d443baeb))
* **company:** complete the setup of the first company and tidy its form ([ec773a8](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/ec773a8b41b93a37801bf5946677d40edf8f31ae))
* **company:** fill in the phone and align the setup wizard fields ([cfdd1bd](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/cfdd1bd8e1c0709b2acc746bacd6e6f39a8a8859))
* **company:** show each address in columns ([9363823](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/9363823ed6f40c2151c8b54df21ce714eb619b94))
* **company:** show only the registration status in the setup wizard ([1485fd2](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/1485fd25e9206e8fe874249064531613ed4cc792))
* find customers and suppliers by CPF or CNPJ without separators ([62970c6](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/62970c64390c0a1de97169c85d2dc36d78ef16fa))
* find customers and suppliers by CPF or CNPJ without separators ([211b1a3](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/211b1a3e88b9e28448d2c4702fef305d7b59371c))
* **form:** hide the sidebar and the comments in every screen ([e02af5a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/e02af5ac87c73144ca6ea96429b17cd5a278e497))
* **forms:** show the native tax withholding fields only when filled ([864986f](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/864986fbbde08925cb1d66a1bfabbca8f8182df7))
* **invoice:** add the missing withholding rows and fill the party data ([db5cd6a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/db5cd6a1ac05a8801f7cc78b9366454b44ad0b7b))
* **invoice:** calculate the taxes of each NFS-e of an invoice ([14af3c0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/14af3c0b90f214b342017f58497b5a24c129e9bf))
* **invoice:** calculate the taxes of each NFS-e of an invoice ([16067e3](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/16067e39c28619fd201ab8a71f995edc4ee7d92a))
* **invoice:** collapse the tax sections and hide the empty amounts ([8328ea2](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/8328ea269cabb2c0f8a750057842fe6ed48f48ae))
* **manifests:** shorten the accounts tab of the company ([856db44](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/856db44f23d78de0b0152a315e18a816bb51dfd5))
* **party:** organize the Customer and Supplier forms as the Company ([0a0f939](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/0a0f93968dc98dfb99875ae1936de1dd63ba01c8))
* **setup:** ask for the CNPJ and address of the first company ([66fce28](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/66fce28f8fea22c4c58bad4e905e10504db8af9e))
* simplify the party and invoice forms ([0dc6ec8](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/0dc6ec81f2596a908c97ea0abf64437fd38a650a))


### Bug Fixes

* address review of registrations and Simples Nacional alerts ([31de4fa](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/31de4fa38a0f3c24c968d014ff94c654f18766c2))
* address review of the ISS rates import ([4280b6a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/4280b6a7d51ca1b36457865b06b4865a3f715e84))
* address review of the search by CPF or CNPJ ([c56cea9](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/c56cea900f1f450f24154cf29bad3d6cfef31291))
* ask only for the months that the revenue report uses ([2c7fc1f](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/2c7fc1f8e1108e52b811551f430d7528371a0409))
* **company:** address the review of the first company setup ([f4b2a12](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/f4b2a1265d4e755deafb52757135674d3064ae42))
* **company:** keep the default accounts when activities change ([365ee0b](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/365ee0bf12bc46289051c1dcb30f1decdd6140ef))
* **company:** recognize the accounts whatever their number and add missing ones ([beb9281](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/beb928134fbac64f65a4006fa18dbc7aa7374e62))
* deduct the withheld ISS and require its rate ([781ed82](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/781ed820b19b743bf169ce977aa6bbd0657c76f3))
* import the current ISS rates file and accept Enter in the search by tax ID ([268e5e0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/268e5e0dfce9717322c0cdcb9f82ab03d95fe141))
* import the current ISS rates file and accept Enter in the search by tax ID ([b336dfa](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/b336dfa6bcf3956aa284f54e7e17f9c993454715))
* **invoice:** choose the added template by service and keep its ISS out of the DAS ([da6a4a5](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/da6a4a5504757a4ff0b21a4fe9f052242e78da68))
* **invoice:** keep a typed ISS rate that is the one of the municipality ([50597a2](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/50597a28596b87e00c8a4172e60cbd710504f716))
* **invoice:** keep the added ISS rows equal to the ISS of the draft ([471b407](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/471b407254c1e27df5cb6959f9796bf406c94895))
* **invoice:** keep the choices and the amounts of each service ([4339b53](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/4339b53f216889bd3e973f92ee6d64d70942281c))
* **invoice:** keep the taxes equal to the invoice in every save ([a394f3e](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/a394f3e8cfc9f890fd9e54e1b93f7f273fc96aeb))
* **invoice:** keep typed taxes in copies and the original base in returns ([0d62063](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/0d62063286b193f7e1ef7038d9f4b479e5aa9955))
* **invoice:** return the taxes in the accounts of the original invoice ([a18ca85](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/a18ca857f36a9c43cb53a2dde7d66acfd34a8108))
* **invoice:** take the withheld ISS out of the total and require its rate ([55e1c3f](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/55e1c3f5537fd72a256c09ec16a3cdb0e008f183))
* keep the invoice taxes equal to what the user changes ([1e5e09c](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/1e5e09cab899be2e6a8f0d92a945761fdd06531d))
* keep the Simples Nacional rules of 2026 until February 2027 ([9e9b2dc](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/9e9b2dce7b706ed0033b67887f666d2fdc8816e6))
* keep the Simples Nacional rules of 2026 until February 2027 ([6750f1a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/6750f1a0513bbd3eafc1dd3a37512b1a692b5bdd))
* **simples:** keep the year totals and the source without a complete RBT12 ([2895cb6](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/2895cb66521eb354d20422fd3b73030e42b77a26))
* warn about inconsistent records and clarify Simples Nacional ([c67410a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/c67410a182c62e8d3c0556b7189a5388ad186d2f))
* warn about inconsistent records and clarify Simples Nacional ([7364470](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/736447044df7e67afd14a9ae5f74805293f6a8a8))


### Documentation

* **company:** format the chart of accounts tables ([8e41f1a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/8e41f1a86a5ff8a6eb3e63e066680aa01976a997))
* complete the reviewed roadmap items and remove unused screenshots ([7c7ebdd](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/7c7ebdd8af9251351dded236f18e368ff6dcb250))
* explain how the taxes follow the invoice ([09710c6](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/09710c69e335d15174cf0d772456519409085550))
* **roadmap:** add the accounting features and reorder the next versions ([788fe1c](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/788fe1c4ba1df5e6c560aad38e2e56d6c2775e61))
* **roadmap:** add the accounting features and reorder the next versions ([effcf98](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/effcf980c6bee7ecc79435bb140603e3a9295473))

## [0.16.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.15.0...v0.16.0) (2026-12-28)


### Features

* calculate the federal withholdings of service invoices ([6840745](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/6840745612c744318c3787a90005e81b9e459396))
* calculate the federal withholdings of service invoices ([7d40c20](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/7d40c20cec96b247b9b6cfc2b4fa82178c0b5f75))


### Bug Fixes

* address the review of the federal withholdings ([7793cbd](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/7793cbd4eee41383c73c4ea379cf0e42c559d71c))
* keep the exact withheld amount when only some items have withholdings ([8f758b4](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/8f758b41f1bcc2a6cb7f48b5997e94ea6840d6b4))
* **manifests:** escape the values of the Brazilian address template ([13bc3a9](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/13bc3a9db772fe560b7a33bf25318d27c1b51f58))
* **manifests:** escape the values of the Brazilian address template ([c17d202](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/c17d2028807b055ae4ef8713f273220e65f28e72))


### Documentation

* remove v0.16.0 from the next versions ([9d76769](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/9d76769c592055b165c6a04ddfd03a517ca8e767))
* **taxes:** align guides with calculation and API contracts ([a60907c](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/a60907cb1629ecc8bb836111571fc35145cdf915))
* **taxes:** align guides with calculation and API contracts ([13dcc02](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/13dcc021d32c8a44663c2ec2f13bbdc6bf45517c))

## [0.15.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.14.0...v0.15.0) (2026-12-27)


### Features

* create the Simples Nacional, IBS and CBS accounts of new companies ([f5495c2](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/f5495c2294b0d34f1f8907098c7405a7cb432add))
* create the Simples Nacional, IBS and CBS accounts of new companies ([d4eb6bb](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/d4eb6bba70f13fb057b4f947f48c9ccf28a97289))
* show the IBS and CBS paid in the Simples Nacional in the sales invoice ([c0e412b](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/c0e412b4c36f484571fbd647b805e3bedede33ba))


### Bug Fixes

* set up copied charts that miss the group of a tax account ([930eada](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/930eada9c7c07a88bdf5b1b5a52581f670226a10))


### Documentation

* add the IBS and CBS of Simples Nacional to the glossary ([3d0593e](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/3d0593e1484f8def89e37db49d77c0babbd52242))

## [0.14.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.13.1...v0.14.0) (2026-12-27)


### Features

* add the IBS and CBS rates by period ([a1e5a07](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/a1e5a0783d7e2b9c88a914ef27c9c21c968bcade))
* add the IBS and CBS rates by period ([55f2c3a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/55f2c3a8b440d39240eac1993ebb806198454f12))
* add the IBS and CBS tax classification and operation indicator tables ([e2bf605](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/e2bf6058060b21ab19f34608b86d3b65696b0dfe))
* add the IBS and CBS tax classification and operation indicator tables ([ed2e4be](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/ed2e4be423b6d555ed83ce9c15d767514a7815a0))
* calculate the IBS and CBS of services in the sales invoice ([427fdbc](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/427fdbca7b5da7f51bfccd7649d9294e20451928))
* calculate the IBS and CBS of services in the sales invoice ([035c587](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/035c587fcb0fd6f889cd3fd17e4444d9ebbcbcb0))


### Bug Fixes

* show the IBS and CBS percentages as numbers in the lists ([1257f81](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/1257f819038ab157d6719fc2850a2eaa88cbbd43))
* warn about IBS and CBS without rates or with an unsupported operation indicator ([da27a6c](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/da27a6c7dde0b86a0d9544dc541939a38df6ce6a))

## [0.13.1](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.13.0...v0.13.1) (2026-12-26)


### Bug Fixes

* update the Simples Nacional tables to CGSN Resolution 199/2026 ([9e1593e](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/9e1593e2f4422186c2e7236e0a3a29a416fb1417))
* update the Simples Nacional tables to CGSN Resolution 199/2026 ([3a96214](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/3a96214fa084f0fd9bb1cbc76e96f74cd3429fd3))


### Documentation

* follow the changelog and documentation rules in the 0.13.1 notes ([06eb90d](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/06eb90da874882d736d406c9373a773dbe02467a))

## [0.13.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.12.0...v0.13.0) (2026-12-26)


### Features

* change the license to GPL-3.0 ([899643b](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/899643b240262c7e2aae3eb3d009f3888d1b3ba3))
* change the license to GPL-3.0 and adopt the new visual identity ([a83670d](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/a83670de60fb959366ca01a2bbc8e8230c1e5322))
* let other apps add items to the BR menu ([4d9f4c9](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/4d9f4c92a123894f8ab1b963c5bb818f2f6a7c5d))
* let other apps add items to the BR menu ([8c5a991](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/8c5a991c7d6a1499b5ccc42593be4a2c881915b1))
* list the fiscal documents of Brazil Compliance DF-e in the BR menu ([bd88fba](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/bd88fba3000a7a0db2a9666dd41c3f621d8315d5))
* list the fiscal documents of Brazil Compliance DF-e in the BR menu ([ea6dec6](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/ea6dec64499a532356d5999322c23f0e9c4780b2))


### Documentation

* adopt the new visual identity ([99a1801](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/99a1801504a911fc039347701a2105e5083bd8de))

## [0.12.0](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/compare/v0.11.0...v0.12.0) (2026-12-26)


### ⚠ BREAKING CHANGES

* the app is installed as brazil_compliance instead of erpnext_brazil. Imports, API paths and bench commands use the new name. There is no upgrade path from 0.11.0.

### Features

* rename the app to Brazil Compliance ([ceace1a](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/ceace1a8c5b6d4bb829e771411e7cd49df5775ac))


### Documentation

* update docs/changelog.md ([822ca55](https://github.com/DEV-ASSESSORIA-TECH/brazil-compliance/commit/822ca5572c9939bce97abbe4521a2bd3a7c473cc))

## [0.11.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.10.0...v0.11.0) (2026-12-24)


### Features

* calculate Simples Nacional rates, withheld ISS and PGDAS-D revenue ([670cd4a](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/670cd4aa78f9bc597e6c918b7d0d9cfbfdfc1ff5))
* calculate Simples Nacional rates, withheld ISS and PGDAS-D revenue ([cea7f58](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/cea7f58a26f3858a89da987d962413d4015dad84))
* replace the default tax templates of new companies in Brazil ([f555b2b](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/f555b2b2071887b4cbfebdd4071864b92e75a869))
* replace the default tax templates of new companies in Brazil ([c1e00cc](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/c1e00ccc5f82a378a7f86a91215cee0d0047ff97))


### Bug Fixes

* correct the issues found in the 0.11.0 review ([6dce589](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/6dce5896bd1dab809727c24c06a64d1eb241ed62))
* correct the issues found in the 0.11.0 review ([7715050](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/77150509e870e7dcd62d00333b92368e5a162377))
* do not assume missing payroll, revenue or taxes in Simples Nacional ([d44bfa8](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/d44bfa8b443ab50ec057acf793775fa25b48b145))
* keep cents in totals, complete addresses and typed payroll ([448bfbf](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/448bfbf9a8ee004950ce762418fc6ca297185479))
* keep the cents of totals in reais and print complete addresses ([61b1fe3](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/61b1fe38b41aca6219107b94198eb7d18470ae26))
* keep the payroll typed before Tab when filling in previous months ([e3af767](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/e3af767eff1bb80c9bfc7ed96cd0635a779f4270))


### Documentation

* add screenshots of addresses and phones ([d72a0c7](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/d72a0c71e7d4a207dcd116b371438f87a8f265cc))
* add screenshots of customers and suppliers ([b9cb875](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/b9cb875809a2a0c5dc692331717d95366790d3a3))
* add screenshots of service items ([ba420e6](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/ba420e68bcd8c813d3a665f02250d9a3cdad6ff9))
* add screenshots of the BR menu and tables ([3e331cb](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/3e331cb685d682b0337238e3b52d79d1bdfb8e66))
* add screenshots of the company setup ([25e8a15](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/25e8a1500534c55c441583a3dc5faaedc641d5b5))
* add screenshots of the ISS rates and the Simples Nacional report ([cd9c563](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/cd9c5639d4f048fda1e0131c4e182ce87aa23067))
* add screenshots of the PGDAS-D report and the credit note ([1dcb24f](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/1dcb24fcdcf5199bfbc7791b59ba5d9bc8ab5309))
* add screenshots of the regular regime, purchase and print ([8426515](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/84265159320e0ee55913aecf40db5f78ef39a7ed))
* add screenshots of the Simples Nacional invoices ([35cdb2b](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/35cdb2b87fb831a4d96da734e662a437301de6d3))
* add screenshots of the Simples Nacional limit alerts ([a118ed8](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/a118ed85031ff2c638766d33402400f1c556ee76))
* add screenshots of the Simples Nacional months ([ad40961](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/ad40961db769d4efe6978aecdda2aa2f2314692b))
* crop the ISS rates import screenshot ([582b85f](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/582b85fe6b102fbaad8811bd00c1b7c4dedea0c3))
* fix inconsistencies between pages and remove the generator notice ([91768f6](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/91768f6f609252cf4bb1a8d49c9eb52c1ea6fc80))
* install the latest release in the README and complete the sources ([613650e](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/613650eefed7e4c001b5c6140a7829e77487d17b))
* rebuild the home page around one screenshot and entry points ([dd188f7](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/dd188f784e067c37b431d3823ba297b5f6b00f96))
* remove the maintainer commit rule and a reference without a link ([efffeb2](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/efffeb21b1fd166146837440ee7581b24ffc5174))
* restore conditions lost in the reorganization and keep published anchors ([a430946](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/a4309466ecb7a65327a0097fa7194f863c776802))
* restore the logo, colors, menu and width of the home page ([cb677d0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/cb677d00585704989abb9ddc040de5c340529cd1))
* retake the invoice screenshots with the exact total ([4df8485](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/4df84856abc8dc83267265ef7d548ee457c1fb94))
* **roadmap:** complete the features validated for 0.11.0 ([a69c6a7](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/a69c6a7ad07e70a7b1d8443b921638c07afbdc43))
* **roadmap:** plan the versions after 0.11.0 ([966a28d](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/966a28d26a13301328d38016a65f628e0f682af2))
* separate usage from rules and illustrate the documentation ([d6ece88](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/d6ece88c825ee6f1ec5aa4ec677a8fa2882f4c23))
* separate usage from rules and illustrate the usage pages ([8b9b6ac](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/8b9b6ac49530c76090d7f4c500bcaaea61a9803c))
* update screenshots changed by the 0.11.0 fixes ([ed6022a](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/ed6022a4225b284e1de78abb9e876116458fba33))

## [0.10.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.9.0...v0.10.0) (2026-12-23)


### Features

* add a Brazilian print format for the sales invoice ([af7d3ed](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/af7d3edef4c9c535b0e6996b00251ad1d494cfdd))
* add a Brazilian print format for the sales invoice ([050d07d](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/050d07dd6a3c236b9601be3cc4c9642bdc9cab79))
* **company:** simplify the creation of a Brazilian company ([48a69c2](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/48a69c262cca5515bd2655b9d55d14cdd77f13c0))
* **company:** simplify the creation of a Brazilian company ([4c7f403](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/4c7f4037beea36f204eee1b5c78708d38e5639e5))
* create customers, suppliers and addresses in dialogs ([6a926c5](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/6a926c5e3697449a1f5fb670a129d838164308ef))
* create customers, suppliers and addresses in dialogs ([763a8e7](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/763a8e7a65c53891f22634ee1553f119d13a49b3))
* **iss:** import the ISS rates in a dialog ([dec0814](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/dec0814cb5562b96993aacaa2517dffa123688d7))
* simplify the creation dialogs and the secondary CNAEs ([084c92a](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/084c92a52103b6f1d5436fcfa1234ff3b67c1108))
* simplify the creation dialogs and the secondary CNAEs ([3ce69bf](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/3ce69bfa7d9df0096aab87048776897f9f131542))
* simplify the result of the ISS rates import ([1630dcd](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/1630dcddfe0eeb58d69ad3b497425b9369a88801))


### Bug Fixes

* **company:** ignore malformed state registrations and stale addresses ([2dddd69](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/2dddd698d35d453b2b7633dd377a7e5e9c49b266))
* identify included taxes and show the balance in the account currency when printing ([947f7a5](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/947f7a5436f07799e24dfab6994502f9e58e9259))
* keep the primary address and the site's fields in the creation dialogs ([b8adb18](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/b8adb184892b816ec8f6fdb13f3d14dce8e2c097))
* suggest the municipalities of the company addresses in the ISS rates import ([32f1637](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/32f1637330eea9a1673fcc217de6284ada58d7be))


### Documentation

* organize the site by subject and split the long pages ([fef06ea](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/fef06ea7b3283720dc7566419a21e45c56d49e6a))
* organize the site by subject and split the long pages ([8d85c24](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/8d85c24c69f6f219acae18fccd02e0296af43ccb))
* show the grouped navigation in the sidebar ([bb072aa](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/bb072aaf6382859639972c400b4dd08af50a7f5b))
* tell to build the assets when updating ([c1bad3f](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/c1bad3fc39ef05f60b2b55ee28eef1ee86f5b239))

## [0.9.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.8.0...v0.9.0) (2026-12-23)


### Features

* **iss:** calculate and check the ISS of sales invoices ([eb30341](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/eb30341d986a76e8fd80d3996b20fe278e348c98))
* **iss:** calculate and check the ISS of sales invoices ([19746c4](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/19746c447c865a8712fb4f778efa820112e85813))


### Bug Fixes

* **customer:** find a head office whose CNPJ starts with a separator ([2121cd6](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/2121cd6279164e15627b93726ca09898b2e3ebbf))
* **iss:** repeat the original ISS in returns and drop outdated rates ([5ea7883](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/5ea7883082b8223fba053ae586d009fd599b9ebe))

## [0.8.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.7.0...v0.8.0) (2026-12-22)


### Features

* **customer:** store the CNPJ registration data ([abeac9a](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/abeac9a9e966eee51a9fe339622988d150da782a))


### Bug Fixes

* **customer:** keep the CNPJ registration when only separators change ([3706024](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/37060246f7d808d206774724bdaac722702bd6c7))


### Documentation

* **changelog:** date the 0.7.0 release ([706dbf1](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/706dbf1cb43bbfef3d83da234f3acc56c59da2a9))
* **roadmap:** remove the published 0.7.0 ([4d85f4a](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/4d85f4a00a4107acda240e8a8ad994da823fd23f))

## [0.7.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.6.0...v0.7.0) (2026-12-22)


### Features

* **item:** classify services with the NFS-e national list and NBS ([298898e](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/298898ec02b5140ac9595c57ce2900d7c3f809fd))


### Documentation

* **roadmap:** plan the CNPJ registration data for 0.8.0 ([52d9c42](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/52d9c427d4d406b508b67ec185be740c2113d1bc))
* **roadmap:** remove the published 0.6.0 ([6a7e4bb](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/6a7e4bbb459b8157c866b9cd8844d59a4e35a663))

## [0.6.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.5.0...v0.6.0) (2026-12-22)


### Features

* **phone:** validate and format Brazilian phone numbers ([bfb1e03](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/bfb1e0330f32661b64ab8ff3cadb3bfe8d561702))
* **phone:** validate and format Brazilian phone numbers ([71a2d55](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/71a2d553f1be6cb368bc55200e5d59e01bd9b87e))


### Documentation

* **changelog:** date the 0.6.0 release ([dec287b](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/dec287bd14ed65fa36d2d3c3a33fc395a5ef761d))

## [0.5.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.4.0...v0.5.0) (2026-12-22)


### Features

* **lookups:** fill in an address from its CEP ([c224787](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/c22478739508d98016c900e1c4c7e26f03c9788f))
* **lookups:** fill in an address from its CEP ([76bbb57](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/76bbb57129595443b842e1bdfa3e5f40e203882b))
* **lookups:** fill in registration data from a CNPJ ([73064bd](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/73064bd66bd438edb38fecd2d71982f7d7e7b049))
* **lookups:** fill in registration data from a CNPJ ([24fc685](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/24fc6854dfe2870f33bcf1af79fbc4d3eaf574f4))


### Bug Fixes

* **lookups:** handle malformed answers and stale forms ([e8d37dc](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/e8d37dc4f60f53eb36666531cfd1ae7435b6369c))
* **lookups:** keep CNPJ lookups consistent with the record ([d6fe892](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/d6fe892eba33287dc9df3a8e181839c2fbee11e4))
* **lookups:** show one secondary CNAE per line ([69932d0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/69932d0f8d1eecca4713f049b4f834568f694f2a))


### Documentation

* add a user changelog and a page of external sources ([c0022ff](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/c0022fff7049e672d2b9155d167dbcaa0d116649))
* add a user changelog and a page of external sources ([8c98407](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/8c98407acf8ae9bfd93971de68ca38b9df743d04))

## [0.4.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.3.0...v0.4.0) (2026-12-22)


### Features

* **cnae:** add the IBGE CNAE table and main and secondary CNAEs ([278682b](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/278682b6956dcca1d16d225fdbd2924790315a62))
* **cnae:** add the IBGE CNAE table and main and secondary CNAEs ([ad73e24](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/ad73e246a005ff7b8675d35a6bd75f1c93f13186))

## [0.3.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.2.0...v0.3.0) (2026-12-22)


### Features

* add legal and trade names and validate customers by linked address ([180e004](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/180e004d4db8aedaf559d2ecd618089d526a4c6a))
* add legal and trade names and validate customers by linked address ([e8bc806](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/e8bc80612f9f0dd4e5ac7b5faa05ce7dec1b815c))
* keep the native name as nickname and add the legal name to customers and suppliers ([2bc4fba](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/2bc4fbabb7e5ff5d18172e411fe46046284f1e20))
* **validators:** validate state registration ([d998012](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/d9980128ea5c82e7d57996a5e62c68baa55984c1))
* **validators:** validate state registration ([9b14c32](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/9b14c32685bf02c0be67cd49cf519c317a025f7d))


### Bug Fixes

* **validators:** verify formatted state registration ([70eaaeb](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/70eaaeb3b4ba45293bcae945380efbe9bcf092fa))


### Documentation

* **roadmap:** state that prints call get_legal_name explicitly ([6659ad1](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/6659ad195cba63309bcc887d311123af0e6bd7dd))

## [0.2.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.1.0...v0.2.0) (2026-12-21)


### Features

* **municipality:** add IBGE municipality catalog and address validation ([070f6ec](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/070f6ecd01ec81a8ca0434ecae60c036019de1b2))


### Documentation

* **roadmap:** confirm reviewed deliverables ([318a71c](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/318a71c2ee9ed52a1c9e718640bf1e6addfd2147))
* **roadmap:** fix Markdown formatting ([04cd422](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/04cd4223d01faa1346eb340273451f744ae5bd17))

## [0.1.0](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/compare/v0.0.1...v0.1.0) (2026-12-17)


### Features

* add Brazilian custom fields, CPF and CNPJ validation and pt-BR translations ([168486b](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/168486bd5573665cd6dffba4970d257a02ffac1c))
* initialize app skeleton and project documentation ([0819736](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/0819736ee8bfd20059207a8f99b08c38f62fbf08))
* **provisioning:** embed frappe-provisioning and apply on migrate ([7b808cb](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/7b808cb605245609b6fafbd6266a7db139f08d76))
* validate Brazilian addresses and tax regime and add party fiscal fields ([889ef8c](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/889ef8c355a87319b636f86a2e9d36e7ebaa8c00))
* validate Brazilian addresses and tax regime and add party fiscal fields ([9c7da49](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/9c7da49ba70c2a3037df24a8ab4b45927039f470))
* **validators:** validate customer tax ID by primary address country ([afa8c4e](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/afa8c4e3ad6f4b0791f075c659caa47e71f0ee6e))


### Documentation

* add ISS rules and configuration with native tax templates ([8aa7584](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/8aa7584df1f8774ece0e45542ac1656696554286))
* publish a documentation site with checked links and pages ([36d7a70](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/36d7a709731163f798ba68b2545800d2192d24d7))
* **readme:** improve the public project presentation ([0abd699](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/0abd699171bd28f9a279fd52a8f414e7c6ae6e6a))
* **readme:** improve the public project presentation ([a846660](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/a84666096b34ff72f3a4adde6cf7875bb38900c6))
* **readme:** restore the release badge and center the wordmark ([f3e6910](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/f3e6910265c32c3492cd303a9134a111eb646e1e))
* **roadmap:** expand localization scope with dependencies and acceptance ([5616140](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/5616140e18bd5f77803798eae68ff23b9d9e2311))
* track every feature with its status in the roadmap ([73701e4](https://github.com/DEV-ASSESSORIA-TECH/erpnext-brazil/commit/73701e4db1e88263b2faee1a3f841d73e19abb1c))
